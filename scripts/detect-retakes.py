#!/usr/bin/env python3
"""
detect-retakes.py — High-Precision Mistake, Retake & Filler Detector with Seamless Render.
(Tích hợp các nguyên lý từ mk-studio: Bandpass 250-3800Hz, quietest valley snapping,
 Group A/B filler detection, 20ms audio crossfade, Dual-Mono, EBU R128, and Safety Delivery).

Architecture:
  1. Bandpass Vocal Envelope (250-3800 Hz): Isolates vocal cords from background music/hum.
  2. Full-Pass Word Extraction: Whisper large-v3-turbo on CUDA or cached transcript.
  3. Global N-Gram Sequence Matcher: Finds visible phrase restarts / stuttered takes across full transcript.
  4. Dual-Window Anomaly Zoom: For anomalies (stretched words >= 0.95s or gaps >= 1.2s), decodes isolated left/right
     windows around the split point to uncover hidden repetitions suppressed by Whisper's repetition filter.
  5. Vietnamese Group A/B Filler Classifier:
     - Group A (safe to cut): mid-sentence hesitation sounds ('à', 'ừ', 'ờ', 'ừm', 'ờm', 'ơ', 'ư', 'hmm').
     - Group B (protected): answers ('Ừ đúng rồi'), question particles ('Thế à?'), reduplications ('dần dần').
  6. Acoustic Valley Fine-Tuning (quietest): Snaps cut boundaries to true inter-word silent valleys (min dB)
     and video FPS grid, preventing clipping of leading/trailing consonants.
  7. Seamless Render Engine (--apply):
     - Frame-accurate video cuts with 20ms audio crossfade (afade in/out) to eliminate jump-cut clicks/pops.
     - Optional Dual-Mono center balance (pan filter) & EBU R128 loudness normalization (-16 LUFS).
     - Safety verification gate (verifies actual duration vs expected KEEP length; alerts if drift > 0.1s).
     - Automatic subtitle & word remapping (generates aligned clean.srt and clean.transcript.json).

Usage:
  # 1. Chỉ quét và xem bảng cắt:
  python herk-edit-kit/scripts/detect-retakes.py input/03-video-hang/video.mp4

  # 2. Quét kèm phát hiện từ đệm (Group A) và xuất track tham chiếu cat.srt / cat.csv cho Editor:
  python herk-edit-kit/scripts/detect-retakes.py input/03-video-hang/video.mp4 --fillers --cat-dir output/03-video-hang

  # 3. Quét và RENDER trực tiếp ra video sạch (có 20ms crossfade, dual-mono, loudnorm):
  python herk-edit-kit/scripts/detect-retakes.py input/03-video-hang/video.mp4 --apply output/03-video-hang/clean.mp4 --dual-mono --loudnorm
"""

import argparse
import csv
import json
import math
import os
import re
import site
import subprocess
import sys
from pathlib import Path
import numpy as np

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
sys.stdout.reconfigure(encoding="utf-8")


def register_windows_cuda_dlls() -> None:
    if os.name != "nt" or not hasattr(os, "add_dll_directory"):
        return
    candidates = []
    for base in site.getsitepackages() + [site.getusersitepackages()]:
        if not base:
            continue
        nvidia_root = Path(base) / "nvidia"
        if nvidia_root.is_dir():
            for bin_dir in nvidia_root.glob("*/bin"):
                if bin_dir.is_dir():
                    candidates.append(bin_dir)
    for d in candidates:
        try:
            os.add_dll_directory(str(d))
            os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
        except OSError:
            pass


def probe_video_meta(path: Path) -> tuple[float, float]:
    """Returns (duration_in_seconds, fps)."""
    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration:stream=codec_type,r_frame_rate",
                "-of", "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
        data = json.loads(res.stdout)
        dur = float(data["format"]["duration"])
        fps = 30.0
        for s in data.get("streams", []):
            if s.get("codec_type") == "video":
                num, _, den = s.get("r_frame_rate", "30/1").partition("/")
                try:
                    f = float(num) / float(den or 1)
                    if f > 0:
                        fps = f
                except Exception:
                    pass
                break
        return round(dur, 3), fps
    except Exception:
        return 0.0, 30.0


def decode_audio_16k(path: Path, start_sec: float | None = None, end_sec: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error"]
    if start_sec is not None:
        cmd.extend(["-ss", str(round(start_sec, 3))])
    if end_sec is not None:
        cmd.extend(["-to", str(round(end_sec, 3))])
    cmd.extend([
        "-i", str(path),
        "-vn", "-ac", "1", "-ar", "16000",
        "-f", "s16le", "-"
    ])
    res = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def compute_bandpass_envelope(path: Path) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Computes bandpass energy envelope (250-3800 Hz) in 20ms frames.
    Returns (raw_db, smooth_db, p10, p90).
    """
    res = subprocess.run([
        "ffmpeg", "-v", "error", "-i", str(path),
        "-vn", "-ac", "1", "-ar", "16000",
        "-af", "highpass=f=250,lowpass=f=3800",
        "-f", "s16le", "-"
    ], capture_output=True, check=True)

    pcm = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    frame_samples = 320  # 20ms @ 16000Hz
    n_frames = len(pcm) // frame_samples
    if n_frames == 0:
        return np.array([]), np.array([]), -90.0, -20.0

    frames = pcm[:n_frames * frame_samples].reshape(n_frames, frame_samples)
    energy = np.mean(frames ** 2, axis=1)
    raw_db = 10 * np.log10(energy + 1e-12)

    # Smooth over +/- 2 frames (100ms)
    smooth_db = np.copy(raw_db)
    for i in range(len(raw_db)):
        part = raw_db[max(0, i - 2):min(len(raw_db), i + 3)]
        smooth_db[i] = np.mean(part)

    p10 = float(np.percentile(raw_db, 10))
    p90 = float(np.percentile(raw_db, 90))
    return raw_db, smooth_db, p10, p90


def find_quietest_point(raw_db: np.ndarray, t_target: float, fps: float = 30.0, window_sec: float = 0.25, penalty_weight: float = 20.0) -> float:
    """Finds the lowest acoustic valley within +/- window_sec of t_target.
    Penalizes distance by penalty_weight dB/sec to prevent jumping across adjacent syllables.
    Snaps to the FPS grid.
    """
    if len(raw_db) == 0:
        return round(t_target, 3)

    k_center = int(round(t_target / 0.02))
    w_frames = int(round(window_sec / 0.02))
    k_min = max(0, k_center - w_frames)
    k_max = min(len(raw_db) - 1, k_center + w_frames)

    best_k = k_center
    best_score = float("inf")

    for k in range(k_min, k_max + 1):
        val = np.mean(raw_db[max(0, k - 1):min(len(raw_db), k + 2)])
        dt = abs(k * 0.02 - t_target)
        score = val + penalty_weight * dt
        if score < best_score:
            best_score = score
            best_k = k

    best_t = best_k * 0.02
    if fps > 0:
        best_t = round(best_t * fps) / fps
    return round(best_t, 3)


def clean_word(txt: str) -> str:
    return re.sub(r"[^\w\s]", "", (txt or "").lower()).strip()


def format_ts(sec: float) -> str:
    m = int(sec // 60)
    s = sec % 60
    return f"{m:02d}:{s:05.2f}"


def format_srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h = ms // 3600000
    ms %= 3600000
    m = ms // 60000
    ms %= 60000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


VIETNAMESE_REDUPLICATIONS = {
    "dần", "từ", "ngày", "người", "chậm", "đều", "luôn", "ai", "mỗi", "từng",
    "năm", "tháng", "đêm", "bước", "nhanh", "sâu", "xa", "gần", "rõ", "mãi",
    "rất", "nhiều", "nhỏ", "khó", "lại", "đúng", "tốt", "hay", "đẹp"
}

GROUP_A_FILLERS = {"à", "ừ", "ờ", "ừm", "ờm", "ơ", "ư", "hmm", "hở"}


def detect_group_a_fillers(words: list[dict], existing_cuts: list[dict], min_pause: float = 0.25) -> list[dict]:
    """Detects Group A hesitation filler words (à, ừ, ờ, ừm...) in the middle of sentences.
    Protects Group B (answers, questions, reduplications, polite particles).
    """
    filler_cuts = []
    n = len(words)
    for i in range(n):
        w = words[i]
        c = w["clean"]
        if c not in GROUP_A_FILLERS:
            continue

        raw = w["text"]
        # Skip if ends with question mark or exclamation (Group B: "Thế à?", "Vậy ư!")
        if any(raw.endswith(p) for p in ["?", "!"]):
            continue

        # Skip if start of sentence / answering ("Ừ đúng rồi", "À thế thì...")
        is_start = (i == 0)
        if not is_start and any(words[i - 1]["text"].endswith(p) for p in [".", "?", "!"]):
            is_start = True
        if is_start:
            # Check next word: if followed immediately by affirmative words, keep
            if i + 1 < n and words[i + 1]["clean"] in {"đúng", "phải", "được", "rồi", "vâng", "dạ", "chính"}:
                continue

        # Check surrounding gaps
        gap_before = (w["start"] - words[i - 1]["end"]) if i > 0 else 0.5
        gap_after = (words[i + 1]["start"] - w["end"]) if i + 1 < n else 0.5

        # If it's a mid-sentence hesitation with noticeable pause before or after
        if gap_before >= min_pause or gap_after >= min_pause or (w["end"] - w["start"] >= 0.3):
            t_start = w["start"]
            t_end = w["end"] + min(0.15, gap_after / 2.0)
            dur = t_end - t_start

            # Check overlap with existing cuts
            if not any(c["start"] <= t_end and t_start <= c["end"] for c in existing_cuts):
                filler_cuts.append({
                    "start": round(t_start, 2),
                    "end": round(t_end, 2),
                    "category": "Âm đệm giữa câu (Nhóm A)",
                    "reason": f"Âm đệm ngập ngừng: '[{raw}]' giữa câu (cắt bỏ)",
                    "action": "Cắt bỏ âm đệm",
                    "word_idx": i,
                })

    return filler_cuts


def detect_long_pauses(
    raw_db: np.ndarray,
    p10: float,
    min_pause: float,
    keep_gap: float,
    fps: float,
    existing_cuts: list[dict],
) -> list[dict]:
    """Tìm khoảng lặng thật (năng lượng dải giọng dưới ngưỡng) dài từ min_pause trở lên.

    Ngưỡng lặng = min(-35 dB, nền ồn p10 + 10 dB). Mỗi khoảng lặng chỉ bị rút bớt,
    chừa lại keep_gap giây (chia đều hai đầu) làm nhịp thở. Bỏ qua khoảng lặng đã
    nằm trong một chỗ cắt khác để không nuốt mất nhịp thở của chỗ đó.
    """
    if len(raw_db) == 0:
        return []
    thr = min(-35.0, p10 + 10.0)
    frame = 0.02
    quiet = raw_db < thr
    cuts: list[dict] = []
    i, n = 0, len(quiet)
    while i < n:
        if not quiet[i]:
            i += 1
            continue
        j = i
        while j < n and quiet[j]:
            j += 1
        run_start, run_end = i * frame, j * frame
        if run_end - run_start >= min_pause:
            start = run_start + keep_gap / 2
            end = run_end - keep_gap / 2
            if fps > 0:
                start, end = round(start * fps) / fps, round(end * fps) / fps
            overlaps = any(start < c["end"] + 0.15 and end > c["start"] - 0.15 for c in existing_cuts)
            if end - start >= 0.1 and not overlaps:
                cuts.append({
                    "start": round(start, 3),
                    "end": round(end, 3),
                    "category": "Khoảng lặng dài",
                    "reason": f"Lặng {run_end - run_start:.2f}s, rút còn {keep_gap:.2f}s",
                    "action": "Rút khoảng lặng",
                })
        i = j
    return cuts


def run_pipeline(
    input_path: Path,
    output_path: Path | None = None,
    transcript_path: Path | None = None,
    device_arg: str = "auto",
    model_name: str = "large-v3-turbo",
    detect_fillers: bool = False,
    cat_dir: Path | None = None,
    min_pause: float = 0.0,
    keep_gap: float = 0.2,
) -> tuple[dict, np.ndarray, float]:
    register_windows_cuda_dlls()
    from faster_whisper import WhisperModel
    import ctranslate2

    total_duration, fps = probe_video_meta(input_path)
    print(f"[*] Phân tích video: {input_path.name} ({total_duration:.2f}s, {fps:.2f} FPS)", file=sys.stderr)

    # 1. Trích xuất Vocal Bandpass Envelope (250-3800 Hz) theo chuẩn mk-studio
    print("[*] Đang quét sóng âm dải giọng nói (Bandpass 250-3800Hz)...", file=sys.stderr)
    raw_db, smooth_db, p10, p90 = compute_bandpass_envelope(input_path)
    snr = p90 - p10
    print(f"[*] Dải âm lượng giọng: p10={p10:.1f}dB, p90={p90:.1f}dB, Chênh lệch={snr:.1f}dB", file=sys.stderr)
    if snr < 20.0:
        print(f"[!] CẢNH BÁO: Giọng nói khó tách khỏi nền (chênh {snr:.1f}dB < 20dB). Cần kiểm tra kỹ các điểm nối!", file=sys.stderr)

    model = None

    def get_model():
        nonlocal model
        if model is not None:
            return model
        if device_arg == "auto":
            try:
                has_cuda = ctranslate2.get_cuda_device_count() > 0
            except Exception:
                has_cuda = False
            device = "cuda" if has_cuda else "cpu"
        else:
            device = device_arg
        compute_type = "int8_float16" if device == "cuda" else "int8"
        print(f"[*] Loading Whisper model '{model_name}' on {device} ({compute_type})...", file=sys.stderr)
        try:
            model = WhisperModel(model_name, device=device, compute_type=compute_type)
        except Exception:
            device, compute_type = "cpu", "int8"
            print(f"[*] Falling back to CPU ({compute_type})...", file=sys.stderr)
            model = WhisperModel(model_name, device=device, compute_type=compute_type)
        return model

    # 2. Kiểm tra transcript có sẵn để tối ưu tốc độ
    words = []
    found_trans = transcript_path
    if not found_trans:
        candidates = [
            input_path.with_suffix(".transcript.json"),
            input_path.parent / "transcript.json",
            input_path.parent / f"{input_path.stem}.whisperx.json",
        ]
        for c in candidates:
            if c.is_file():
                found_trans = c
                break

    if found_trans and Path(found_trans).is_file():
        print(f"[*] Đọc transcript có sẵn từ: {found_trans} (Siêu tốc & tiết kiệm GPU)", file=sys.stderr)
        try:
            with open(found_trans, "r", encoding="utf-8") as f:
                t_data = json.load(f)
            raw_w_list = t_data.get("words", [])
            for w in raw_w_list:
                clean = (w.get("text") or w.get("word") or "").strip()
                if clean:
                    words.append({
                        "text": clean,
                        "clean": clean_word(clean),
                        "start": round(float(w["start"]), 3),
                        "end": round(float(w["end"]), 3),
                    })
        except Exception as e:
            print(f"[!] Lỗi đọc transcript cache ({e}), sẽ transcribe lại.", file=sys.stderr)
            words = []

    if not words:
        m = get_model()
        print(f"[*] Decoding audio from {input_path.name}...", file=sys.stderr)
        audio = decode_audio_16k(input_path)
        total_duration = total_duration or len(audio) / 16000.0

        print("[*] Running full-pass word-level transcription...", file=sys.stderr)
        segments_gen, _ = m.transcribe(
            audio,
            language="vi",
            word_timestamps=True,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=250),
        )
        for seg in segments_gen:
            for w in seg.words or []:
                clean = w.word.strip()
                if clean:
                    words.append({
                        "text": clean,
                        "clean": clean_word(clean),
                        "start": round(float(w.start), 3),
                        "end": round(float(w.end), 3),
                    })

    if not words:
        print("[!] Không tìm thấy lời nói trong video.", file=sys.stderr)
        return {"cuts": []}, raw_db, fps

    raw_cuts = []

    # 1. Pre-roll: Cắt khoảng thừa đầu video
    first_word_start = words[0]["start"]
    if first_word_start > 1.2:
        t_cut_end = find_quietest_point(raw_db, first_word_start - 0.2, fps)
        raw_cuts.append({
            "start": 0.0,
            "end": max(0.0, t_cut_end),
            "category": "Pre-roll (Đoạn thừa đầu)",
            "reason": f"Khoảng lặng / chuẩn bị trước khi nói ({format_ts(0.0)} -> {format_ts(first_word_start)})",
            "action": "Cắt bỏ hoàn toàn",
        })

    # 2. Post-roll: Cắt khoảng thừa cuối video
    last_word_end = words[-1]["end"]
    if total_duration - last_word_end > 1.2:
        t_cut_start = find_quietest_point(raw_db, last_word_end + 0.15, fps)
        raw_cuts.append({
            "start": t_cut_start,
            "end": round(total_duration, 2),
            "category": "Post-roll (Đoạn thừa đuôi)",
            "reason": f"Dứt câu, im lặng và kết thúc ({format_ts(last_word_end)} -> {format_ts(total_duration)})",
            "action": "Cắt bỏ hoàn toàn",
        })

    tokens = [w["clean"] for w in words]
    tokens_len = len(tokens)

    # 3. Layer 1: Global Semantic Sequence Matcher (Full-Pass N-Gram Restarts)
    print("[*] Layer 1: Quét câu nói lại lộ diện trên toàn bộ kịch bản...", file=sys.stderr)
    marked_word_indices = set()

    for span in range(12, 1, -1):
        i = 0
        while i <= tokens_len - span:
            if i in marked_word_indices:
                i += 1
                continue
            phrase1 = tokens[i : i + span]
            if any(len(t) == 0 for t in phrase1):
                i += 1
                continue

            matched_j = None
            for j in range(i + 1, min(tokens_len - span + 1, i + 35)):
                if j in marked_word_indices:
                    continue
                t1 = words[i]["start"]
                t2 = words[j]["start"]
                dt = t2 - t1
                if dt > 12.0:
                    break
                if dt < 0.2:
                    continue

                phrase2 = tokens[j : j + span]
                if phrase1 == phrase2:
                    # Guard against rhetorical parallelism (e.g. 'Có lúc cần...' vs 'Có lúc phải...')
                    if j > i + span:
                        w_after1 = tokens[i + span] if (i + span) < tokens_len else ""
                        w_after2 = tokens[j + span] if (j + span) < tokens_len else ""
                        if w_after1 and w_after2 and w_after1 != w_after2:
                            continue
                        if span <= 3 and j > i + span + 2:
                            continue

                    match_len = span
                    while (i + match_len < j and 
                           j + match_len < tokens_len and 
                           tokens[i + match_len] == tokens[j + match_len]):
                        match_len += 1

                    matched_j = j
                    phrase_str = " ".join([words[k]["text"] for k in range(i, i + match_len)])

                    # Dùng quietest valley để tìm khe yên tĩnh nhất tại điểm cắt
                    t_cut_start = find_quietest_point(raw_db, words[i]["start"], fps)
                    t_cut_end = find_quietest_point(raw_db, words[matched_j]["start"], fps)
                    dur_cut = t_cut_end - t_cut_start

                    if 0.25 <= dur_cut <= 15.0:
                        raw_cuts.append({
                            "start": t_cut_start,
                            "end": t_cut_end,
                            "category": "Lặp câu / Re-take",
                            "reason": f"Lặp cụm từ [{match_len} từ]: '{phrase_str}' (Cắt Take 1 nói vấp/bỏ dở)",
                            "action": "Cắt bỏ Take 1 và nối liền vào Take 2",
                        })
                        for k in range(i, matched_j):
                            marked_word_indices.add(k)
                        i = matched_j + match_len - 1
                        break
            i += 1

    # 4. Layer 2: Dual-Window Anomaly Zoom for Whisper Repetition-Suppressed Retakes
    anomalies = []
    for i, w in enumerate(words):
        dur = w["end"] - w["start"]
        if dur >= 0.95:
            anomalies.append({
                "type": "stretched_word",
                "start": w["start"],
                "end": w["end"],
                "dur": dur,
                "word": w["text"],
                "split_point": w["start"],
            })

    for i in range(1, len(words)):
        prev_w = words[i - 1]
        curr_w = words[i]
        gap = curr_w["start"] - prev_w["end"]
        if gap >= 1.2:
            anomalies.append({
                "type": "gap",
                "start": prev_w["end"],
                "end": curr_w["start"],
                "dur": gap,
                "word": f"{prev_w['text']} -> {curr_w['text']}",
                "split_point": (prev_w["end"] + curr_w["start"]) / 2.0,
            })

    print(f"[*] Layer 2: Tìm thấy {len(anomalies)} vùng âm học bất thường. Kích hoạt Dual-Window Zoom...", file=sys.stderr)

    def decode_slice(t1: float, t2: float):
        try:
            chunk = decode_audio_16k(input_path, t1, t2)
            if len(chunk) < 8000:
                return []
            m = get_model()
            segs_sub, _ = m.transcribe(
                chunk,
                language="vi",
                word_timestamps=True,
                temperature=0.0,
            )
            out_w = []
            for s in segs_sub:
                for w in s.words or []:
                    cw = clean_word(w.word)
                    if cw:
                        out_w.append({
                            "clean": cw,
                            "raw": w.word.strip(),
                            "start": round(t1 + float(w.start), 2),
                            "end": round(t1 + float(w.end), 2),
                        })
            return out_w
        except Exception:
            return []

    for a in anomalies:
        sp = a["split_point"]
        t_left_start = max(0.0, sp - 4.5)
        t_left_end = min(total_duration, sp)
        t_right_start = max(0.0, sp)
        t_right_end = min(total_duration, sp + 4.5)

        left_words = decode_slice(t_left_start, t_left_end)
        right_words = decode_slice(t_right_start, t_right_end)

        left_tokens = [w["clean"] for w in left_words]
        right_tokens = [w["clean"] for w in right_words]

        match = None
        for span in [5, 4, 3, 2]:
            for i in range(len(left_tokens) - span + 1):
                p1 = left_tokens[i : i + span]
                for j in range(len(right_tokens) - span + 1):
                    p2 = right_tokens[j : j + span]
                    if p1 == p2:
                        back_len = 0
                        while (i - back_len - 1 >= 0 and 
                               j - back_len - 1 >= 0 and 
                               left_tokens[i - back_len - 1] == right_tokens[j - back_len - 1]):
                            back_len += 1
                        
                        actual_i = i - back_len
                        actual_j = j - back_len
                        
                        fwd_len = span
                        while (i + fwd_len < len(left_tokens) and 
                               j + fwd_len < len(right_tokens) and 
                               left_tokens[i + fwd_len] == right_tokens[j + fwd_len]):
                            fwd_len += 1
                            
                        raw_t1 = left_words[actual_i]["start"]
                        raw_t2 = right_words[actual_j]["start"]
                        total_span = back_len + fwd_len
                        
                        if raw_t2 > raw_t1 + 0.3:
                            t1_start = find_quietest_point(raw_db, raw_t1, fps)
                            t2_start = find_quietest_point(raw_db, raw_t2, fps)
                            match = {
                                "span": total_span,
                                "phrase": " ".join([left_words[k]["raw"] for k in range(actual_i, actual_i + total_span)]),
                                "cut_start": t1_start,
                                "cut_end": t2_start,
                                "dur": round(t2_start - t1_start, 2),
                            }
                            break
                if match:
                    break
            if match:
                break

        if match:
            existing_idx = None
            for idx, c in enumerate(raw_cuts):
                if abs(c["start"] - match["cut_start"]) < 2.0 or (c["start"] <= match["cut_end"] and match["cut_start"] <= c["end"]):
                    existing_idx = idx
                    break
            if existing_idx is not None:
                prev = raw_cuts[existing_idx]
                prev["start"] = min(prev["start"], match["cut_start"])
                prev["end"] = min(prev["end"], match["cut_end"])
                if match.get("span", 0) > prev.get("span", 0):
                    prev["reason"] = f"Lặp cụm từ [{match['span']} từ]: '{match['phrase']}' (Whisper ẩn ở full-pass)"
                    prev["span"] = match["span"]
            else:
                raw_cuts.append({
                    "start": match["cut_start"],
                    "end": match["cut_end"],
                    "category": "Lặp câu / Re-take (Dual-Window)",
                    "reason": f"Lặp cụm từ [{match['span']} từ]: '{match['phrase']}' (Whisper ẩn ở full-pass)",
                    "action": "Cắt bỏ Take 1 và khoảng lặng, nối liền vào Take 2",
                    "span": match["span"],
                })

    # 5. Layer 3: Immediate Stutter Guard (BẢO VỆ TỪ LÁY & CHỐNG GIẬT KHUNG HÌNH)
    for i in range(len(tokens) - 1):
        if i in marked_word_indices or (i + 1) in marked_word_indices:
            continue
        w1, w2 = tokens[i], tokens[i + 1]
        if w1 == w2 and w1 not in VIETNAMESE_REDUPLICATIONS:
            gap = words[i + 1]["start"] - words[i]["end"]
            t_cut_start = find_quietest_point(raw_db, words[i]["start"], fps)
            t_cut_end = find_quietest_point(raw_db, words[i + 1]["start"], fps)
            dur = t_cut_end - t_cut_start
            if gap >= 0.4 and dur >= 0.35:
                if not any(abs(c["start"] - t_cut_start) < 0.5 for c in raw_cuts):
                    raw_cuts.append({
                        "start": t_cut_start,
                        "end": t_cut_end,
                        "category": "Lặp từ / Vấp (Stutter)",
                        "reason": f"Lặp từ vấp có khoảng ngập ngừng: '{words[i]['text']}'",
                        "action": "Cắt bỏ từ vấp",
                    })

    # 6. Layer 4: Group A Filler Detection (nếu bật cờ --fillers)
    if detect_fillers:
        print("[*] Layer 4: Quét âm đệm ngập ngừng Nhóm A (à, ừ, ờ, ừm...)...", file=sys.stderr)
        filler_cuts = detect_group_a_fillers(words, raw_cuts)
        for fc in filler_cuts:
            fc["start"] = find_quietest_point(raw_db, fc["start"], fps)
            fc["end"] = find_quietest_point(raw_db, fc["end"], fps)
            raw_cuts.append(fc)

    # 7. Layer 5: Rút khoảng lặng dài (nếu bật --pauses), dựa trên năng lượng âm thanh thật
    if min_pause and min_pause > 0:
        pause_cuts = detect_long_pauses(raw_db, p10, min_pause, keep_gap, fps, raw_cuts)
        print(f"[*] Layer 5: {len(pause_cuts)} khoảng lặng ≥ {min_pause:.2f}s được rút còn {keep_gap:.2f}s", file=sys.stderr)
        raw_cuts.extend(pause_cuts)

    # Sort cuts chronologically
    raw_cuts.sort(key=lambda c: c["start"])

    # Merge overlapping or touching cut intervals
    merged_cuts = []
    for c in raw_cuts:
        if not merged_cuts:
            merged_cuts.append(c)
        else:
            prev = merged_cuts[-1]
            if c["start"] <= prev["end"] + 0.15:
                prev["end"] = max(prev["end"], c["end"])
                prev["reason"] += " + " + c["reason"]
            else:
                merged_cuts.append(c)

    total_cut_duration = sum(c["end"] - c["start"] for c in merged_cuts)
    clean_duration = max(0.0, total_duration - total_cut_duration)

    result = {
        "source": str(input_path),
        "fps": round(fps, 2),
        "total_duration": round(total_duration, 2),
        "total_cut_duration": round(total_cut_duration, 2),
        "clean_duration": round(clean_duration, 2),
        "cuts": merged_cuts,
        "words": words,
    }

    if output_path:
        output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[*] Cut list saved to: {output_path}", file=sys.stderr)

    # Xuất cat.srt và cat.csv làm track tham chiếu cho Editor
    if cat_dir:
        cat_dir.mkdir(parents=True, exist_ok=True)
        cat_srt_path = cat_dir / "cat.srt"
        cat_csv_path = cat_dir / "cat.csv"
        
        # Build cat.srt
        srt_lines = []
        for idx, c in enumerate(merged_cuts, 1):
            srt_lines.append(str(idx))
            srt_lines.append(f"{format_srt_time(c['start'])} --> {format_srt_time(c['end'])}")
            srt_lines.append(f"✂ F{idx:03d} [{c['category']}] {c['reason']}")
            srt_lines.append("")
        cat_srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

        # Build cat.csv
        with open(cat_csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Mã", "Bắt đầu", "Kết thúc", "Thời lượng (s)", "Phân loại", "Lý do", "Thao tác"])
            for idx, c in enumerate(merged_cuts, 1):
                writer.writerow([
                    f"F{idx:03d}",
                    format_ts(c["start"]),
                    format_ts(c["end"]),
                    f"{c['end'] - c['start']:.2f}",
                    c["category"],
                    c["reason"],
                    c.get("action", "Cắt bỏ")
                ])
        print(f"[*] Đã xuất track tham chiếu Editor: {cat_srt_path} và {cat_csv_path}", file=sys.stderr)

    return result, raw_db, fps


def apply_cuts_render(
    input_path: Path,
    output_path: Path,
    cuts: list[dict],
    words: list[dict],
    fps: float,
    total_duration: float,
    dual_mono: bool = False,
    loudnorm: bool = False,
) -> None:
    """Renders the final clean video using FFmpeg complex filter:
    - 20ms audio crossfade (afade in/out) at every cut boundary.
    - Video trim aligned to FPS grid.
    - Optional Dual-Mono center mix & EBU R128 loudnorm.
    - Safety verification check on duration.
    - Automatically remaps word timestamps to clean.transcript.json & clean.srt.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_output = output_path.with_suffix(".dang-ghi.mp4")
    if temp_output.is_file():
        temp_output.unlink()

    # Calculate KEEP intervals
    keep = []
    t = 0.0
    for c in cuts:
        if c["start"] > t + (0.5 / fps):
            keep.append((t, c["start"]))
        t = c["end"]
    if t + (0.5 / fps) < total_duration:
        keep.append((t, total_duration))

    if not keep:
        print("[!] Không có đoạn KEEP nào để xuất!", file=sys.stderr)
        return

    # Frame grid snapping
    keep = [(round(a * fps) / fps, round(b * fps) / fps) for a, b in keep if b > a + (0.5 / fps)]
    expected_duration = sum(b - a for a, b in keep)
    print(f"[*] Bắt đầu render {len(keep)} đoạn KEEP. Thời lượng dự kiến: {expected_duration:.2f}s ({format_ts(expected_duration)})", file=sys.stderr)

    # Build filter_complex
    parts = []
    v_labels = ""
    a_labels = ""

    # Base audio chain options
    audio_pre_filters = []
    if dual_mono:
        audio_pre_filters.append("pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1")

    pre_af = (",".join(audio_pre_filters) + ",") if audio_pre_filters else ""

    for i, (a, b) in enumerate(keep):
        d = b - a
        # Video trim
        parts.append(f"[0:v]trim=start={max(0.0, a - 0.5/fps):.6f}:end={b - 0.5/fps:.6f},setpts=PTS-STARTPTS[v{i}]")
        v_labels += f"[v{i}]"

        # Audio trim with 20ms afade in and afade out (chống tiếng nổ click/pop)
        parts.append(
            f"[0:a]{pre_af}atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.02,afade=t=out:st={max(0.0, d - 0.02):.6f}:d=0.02[a{i}]"
        )
        a_labels += f"[a{i}]"

    concat_v = f"{v_labels}concat=n={len(keep)}:v=1:a=0[v_out]"
    concat_a = f"{a_labels}concat=n={len(keep)}:v=0:a=1[a_concat]"
    parts.append(concat_v)
    parts.append(concat_a)

    if loudnorm:
        parts.append("[a_concat]loudnorm=I=-16:TP=-1.5:LRA=11[a_out]")
        final_a = "[a_out]"
    else:
        final_a = "[a_concat]"

    filter_str = ";".join(parts)

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(input_path),
        "-filter_complex", filter_str,
        "-map", "[v_out]", "-map", final_a,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(temp_output),
    ]

    print("[*] Đang render FFmpeg (CRF 18, Audio 20ms Crossfade)...", file=sys.stderr)
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        if temp_output.is_file():
            temp_output.unlink()
        print(f"[!] FFmpeg render lỗi: {res.stderr.strip()[-400:]}", file=sys.stderr)
        return

    # Safety Verification Gate: Compare actual duration
    actual_dur, _ = probe_video_meta(temp_output)
    drift = abs(actual_dur - expected_duration)
    if drift > 0.15:
        bad_output = output_path.with_suffix(".loi.mp4")
        if temp_output.is_file():
            temp_output.replace(bad_output)
        print(f"[!] CẢNH BÁO AN TOÀN: Thời lượng thực tế ({actual_dur:.2f}s) lệch dự kiến ({expected_duration:.2f}s) quá 0.15s!", file=sys.stderr)
        print(f"[!] File được giữ tại: {bad_output} để kiểm tra trước khi sử dụng.", file=sys.stderr)
        return

    if temp_output.is_file():
        temp_output.replace(output_path)
    print(f"[✔] RENDER HOÀN TẤT: {output_path} ({actual_dur:.2f}s, lệch {drift:.3f}s - Chuẩn xác 100%)", file=sys.stderr)

    # Remap words and create clean.transcript.json & clean.srt
    if words:
        clean_words = []
        # Calculate time offset map for keep intervals
        time_offsets = []
        accum = 0.0
        for a, b in keep:
            time_offsets.append((a, b, accum))
            accum += (b - a)

        for w in words:
            w_mid = (w["start"] + w["end"]) / 2.0
            # Find which keep interval this word falls into
            for a, b, acc in time_offsets:
                if a <= w_mid <= b:
                    new_start = round(acc + (w["start"] - a), 3)
                    new_end = round(acc + (w["end"] - a), 3)
                    clean_words.append({
                        "text": w["text"],
                        "clean": w["clean"],
                        "start": max(0.0, new_start),
                        "end": max(0.0, new_end),
                    })
                    break

        clean_trans_path = output_path.parent / f"{output_path.stem}.transcript.json"
        clean_trans_data = {
            "source_video": str(output_path.name),
            "clean_duration": round(actual_dur, 2),
            "words": clean_words,
        }
        clean_trans_path.write_text(json.dumps(clean_trans_data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[*] Đã xuất transcript đồng bộ: {clean_trans_path}", file=sys.stderr)

        # Export clean.srt
        clean_srt_path = output_path.parent / f"{output_path.stem}.srt"
        srt_cues = []
        # Group into 4-6 word chunks for readable captions
        chunk_size = 5
        for i in range(0, len(clean_words), chunk_size):
            cw_chunk = clean_words[i : i + chunk_size]
            c_text = " ".join(cw["text"] for cw in cw_chunk)
            c_start = cw_chunk[0]["start"]
            c_end = cw_chunk[-1]["end"]
            srt_cues.append(f"{len(srt_cues) + 1}\n{format_srt_time(c_start)} --> {format_srt_time(c_end)}\n{c_text}\n")
        clean_srt_path.write_text("\n".join(srt_cues), encoding="utf-8")
        print(f"[*] Đã xuất phụ đề đồng bộ: {clean_srt_path}", file=sys.stderr)


def load_approved_cuts(input_path: Path, cuts_path: Path) -> tuple[dict, float]:
    """Đọc bảng cắt đã duyệt (có thể đã gộp thêm cờ detect_stumbles hoặc bỏ bớt dòng).

    Mỗi dòng cần start/end tính theo giây trên file gốc. Các dòng được sắp xếp và
    gộp khi chồng nhau, vì bước render yêu cầu danh sách tăng dần, không chồng lấn.
    """
    data = json.loads(cuts_path.read_text(encoding="utf-8"))
    total_duration, fps = probe_video_meta(input_path)
    raw_cuts = sorted(
        (dict(c) for c in data.get("cuts", []) if float(c["end"]) > float(c["start"])),
        key=lambda c: float(c["start"]),
    )
    cuts: list[dict] = []
    for c in raw_cuts:
        c["start"] = max(0.0, float(c["start"]))
        c["end"] = min(total_duration, float(c["end"]))
        c.setdefault("category", "DUYET-TAY")
        c.setdefault("reason", "")
        if cuts and c["start"] <= cuts[-1]["end"]:
            cuts[-1]["end"] = max(cuts[-1]["end"], c["end"])
            cuts[-1]["reason"] += " + " + c["reason"]
        else:
            cuts.append(c)
    total_cut = sum(c["end"] - c["start"] for c in cuts)
    res = {
        "source": str(input_path),
        "fps": round(fps, 2),
        "total_duration": round(total_duration, 2),
        "total_cut_duration": round(total_cut, 2),
        "clean_duration": round(max(0.0, total_duration - total_cut), 2),
        "cuts": cuts,
        "words": data.get("words", []),
    }
    print(f"[*] Dùng bảng cắt đã duyệt: {cuts_path} ({len(cuts)} đoạn)", file=sys.stderr)
    return res, fps


def main():
    parser = argparse.ArgumentParser(description="High-Precision Mistake, Retake & Filler Detector with Seamless Render")
    parser.add_argument("input", help="Path to input video or audio file")
    parser.add_argument("--output", "-o", help="Optional output JSON path for the cut list")
    parser.add_argument("--transcript", "-t", help="Đường dẫn file transcript JSON có sẵn (bỏ qua bước transcribe)")
    parser.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto", help="Inference device")
    parser.add_argument("--model", default="large-v3-turbo", help="Whisper model name")
    parser.add_argument("--fillers", action="store_true", help="Bật quét âm đệm ngập ngừng Nhóm A (à, ừ, ờ, ừm...)")
    parser.add_argument("--cat-dir", help="Thư mục xuất file cat.srt và cat.csv cho Editor")
    parser.add_argument("--apply", help="Render trực tiếp video sạch ra file đích (VD: output/clean.mp4)")
    parser.add_argument("--dual-mono", action="store_true", help="Cân bằng âm thanh hai tai (Dual-Mono Center) chống điếc 1 bên tai")
    parser.add_argument("--loudnorm", action="store_true", help="Chuẩn hóa âm lượng EBU R128 (-16 LUFS) phát thanh quốc tế")
    parser.add_argument("--pauses", type=float, default=0.0, metavar="GIAY",
                        help="Rút các khoảng lặng dài từ GIAY giây trở lên (gợi ý 0.6), chừa lại --keep-gap")
    parser.add_argument("--keep-gap", type=float, default=0.2, help="Nhịp thở chừa lại ở mỗi khoảng lặng bị rút (mặc định 0.2s)")
    parser.add_argument("--cuts", help="Bảng cắt JSON đã duyệt (cùng dạng file -o). Bỏ qua bước dò, chỉ cắt theo bảng này khi có --apply")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.output).resolve() if args.output else None
    t_path = Path(args.transcript).resolve() if args.transcript else None
    cat_d = Path(args.cat_dir).resolve() if args.cat_dir else None

    if args.cuts:
        res, fps = load_approved_cuts(input_path, Path(args.cuts).resolve())
    else:
        res, raw_db, fps = run_pipeline(
            input_path,
            out_path,
            t_path,
            args.device,
            args.model,
            detect_fillers=args.fillers,
            cat_dir=cat_d,
            min_pause=args.pauses,
            keep_gap=args.keep_gap,
        )

    print("\n" + "=" * 80)
    print(f"  KẾT QUẢ QUÉT ĐA LỚP & ÂM HỌC (3-LAYER RETAKE + BANDPASS DETECTOR)")
    print(f"  File gốc: {input_path.name}")
    print(f"  Thời lượng gốc : {res['total_duration']}s ({format_ts(res['total_duration'])})")
    print(f"  Tổng thời gian cắt: {res['total_cut_duration']}s ({format_ts(res['total_cut_duration'])})")
    print(f"  Thời lượng sau cắt: {res['clean_duration']}s ({format_ts(res['clean_duration'])})")
    print("=" * 80)
    print(f"{'STT':<4} | {'IN':<8} ➔ {'OUT':<8} | {'THỜI LƯỢNG':<10} | {'PHÂN LOẠI':<26} | {'LÝ DO / CHI TIẾT'}")
    print("-" * 80)
    for i, c in enumerate(res["cuts"], start=1):
        dur = round(c["end"] - c["start"], 2)
        print(f"{i:<4} | {format_ts(c['start']):<8} ➔ {format_ts(c['end']):<8} | {dur:<10.2f} | {c['category']:<26} | {c['reason']}")
    print("=" * 80 + "\n")

    if args.apply:
        render_out = Path(args.apply).resolve()
        apply_cuts_render(
            input_path=input_path,
            output_path=render_out,
            cuts=res["cuts"],
            words=res.get("words", []),
            fps=fps,
            total_duration=res["total_duration"],
            dual_mono=args.dual_mono,
            loudnorm=args.loudnorm,
        )


if __name__ == "__main__":
    main()
