#!/usr/bin/env python3
"""Kaizen Retake & Stumble Detector (Dual-Signal: Swallowed-Word + Fine Silence-Split).

Root cause discovered in Video 2:
  Whisper's language model silently smooths over short intra-sentence stumbles
  (e.g. 'Cuối cùng là... [0.42s] cuối cùng là run', 'Sprint... [0.80s] Sprint hoặc...',
  'Triathlon... [0.24s] Triathlon là...'). Standard transcript diffing misses them
  because Whisper deletes the duplicate from the output text.

Dual-signal detection catches them deterministically:
  1. SWALLOWED-WORD ANOMALY: runs word_timestamps=True and flags any word whose
     duration >= --word-dur-thresh (default 0.90s) AND contains an internal energy dip.
     When Whisper deletes a stutter, it dumps the extra 0.9-2.0s onto one adjacent word.
  2. FINE SILENCE-SPLIT BURSTS: splits audio on every energy pause >= --min-silence
     (default 0.22s), transcribes each burst independently (condition_on_previous_text=False),
     and flags prefix/tail-head repetitions OR suspicious short bursts (<1.2s) before a pause
     that trigger Whisper's short-clip hallucination phrases.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transcribe as tr  # noqa: E402

HALLUCINATION_HINTS = (
    "đăng ký kênh",
    "subscribe",
    "ghiền mì gõ",
    "la la school",
    "cảm ơn các bạn đã theo dõi",
    "hẹn gặp lại",
)


def _norm_words(text: str) -> list[str]:
    clean = re.sub(r"[^\w\s]", " ", text.lower())
    return clean.split()


def _similar(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) >= 4 and len(b) >= 4:
        return difflib.SequenceMatcher(None, a, b).ratio() >= 0.68
    return False


def _has_internal_dip(audio: np.ndarray, sr: int, s0: float, s1: float, db_thresh: float = -34.0, min_dip_s: float = 0.14) -> bool:
    """Return True if [s0+0.10, s1-0.10] contains a silence dip >= min_dip_s."""
    t_start = s0 + 0.10
    t_end = s1 - 0.10
    if t_end <= t_start + min_dip_s:
        return False
    step_s = 0.02
    step = int(step_s * sr)
    run = 0
    need = max(1, int(round(min_dip_s / step_s)))
    for i in range(int(t_start * sr), int(t_end * sr) - step, step):
        rms = float(np.sqrt(np.mean(audio[i : i + step] ** 2) + 1e-12))
        db = 20.0 * np.log10(rms + 1e-9)
        if db < db_thresh:
            run += 1
            if run >= need:
                return True
        else:
            run = 0
    return False


def detect_bursts(
    audio: np.ndarray,
    sr: int,
    min_silence_s: float = 0.22,
    db_thresh: float = -35.0,
) -> list[tuple[float, float]]:
    dur = len(audio) / sr
    frame_s = 0.02
    step = int(frame_s * sr)
    is_speech: list[bool] = []
    for i in range(0, len(audio) - step, step):
        rms = float(np.sqrt(np.mean(audio[i : i + step] ** 2) + 1e-12))
        db = 20.0 * np.log10(rms + 1e-9)
        is_speech.append(db > db_thresh)

    min_sil_frames = max(1, int(round(min_silence_s / frame_s)))
    n = len(is_speech)
    i = 0
    while i < n:
        if not is_speech[i]:
            j = i
            while j < n and not is_speech[j]:
                j += 1
            if (j - i) < min_sil_frames:
                for k in range(i, j):
                    is_speech[k] = True
            i = j
        else:
            i += 1

    bursts: list[tuple[float, float]] = []
    i = 0
    while i < n:
        if is_speech[i]:
            j = i
            while j < n and is_speech[j]:
                j += 1
            s0 = max(0.0, i * frame_s - 0.03)
            s1 = min(dur, j * frame_s + 0.03)
            if s1 - s0 >= 0.14:
                bursts.append((round(s0, 3), round(s1, 3)))
            i = j
        else:
            i += 1
    return bursts


def analyze_media(
    media_path: Path,
    model_name: str = "large-v3-turbo",
    language: str = "vi",
    min_silence_s: float = 0.22,
    db_thresh: float = -35.0,
    word_dur_thresh: float = 0.90,
) -> dict:
    tr.register_windows_cuda_dlls()
    import ctranslate2
    from faster_whisper import WhisperModel

    sr = 16000
    audio = tr.decode_audio_16k(media_path)

    try:
        device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
    except Exception:
        device = "cpu"
    compute = "int8_float16" if device == "cuda" else "int8"
    model = WhisperModel(model_name, device=device, compute_type=compute)

    # Signal 1: Full-track word-timestamp scan for Whisper-swallowed stumbles
    swallowed: list[dict] = []
    full_segs, _ = model.transcribe(
        audio, language=language, word_timestamps=True, vad_filter=False, condition_on_previous_text=False
    )
    for seg in full_segs:
        words = seg.words or []
        for idx, w in enumerate(words):
            wdur = round(w.end - w.start, 3)
            if wdur >= word_dur_thresh and _has_internal_dip(audio, sr, w.start, w.end, db_thresh=db_thresh + 1.0):
                ctx = "".join(x.word for x in words[max(0, idx - 3) : min(len(words), idx + 4)]).strip()
                swallowed.append({
                    "reason": "SWALLOWED-WORD",
                    "start": round(w.start, 3),
                    "end": round(w.end, 3),
                    "dur": wdur,
                    "word": w.word.strip(),
                    "context": ctx,
                })

    # Signal 2: Fine silence-split micro-burst comparison
    bursts = detect_bursts(audio, sr, min_silence_s=min_silence_s, db_thresh=db_thresh)
    items: list[dict] = []
    for idx, (s0, s1) in enumerate(bursts):
        seg_a = audio[int(s0 * sr) : int(s1 * sr)]
        segs, _ = model.transcribe(seg_a, language=language, vad_filter=False, condition_on_previous_text=False)
        txt = " ".join(x.text.strip() for x in segs).strip()
        items.append({"idx": idx, "start": s0, "end": s1, "dur": round(s1 - s0, 3), "text": txt})

    flags: list[dict] = []
    for k in range(len(items) - 1):
        a, b = items[k], items[k + 1]
        w1, w2 = _norm_words(a["text"]), _norm_words(b["text"])
        if not w1 or not w2:
            continue
        low_a = a["text"].lower()
        reason = None
        if any(h in low_a for h in HALLUCINATION_HINTS) and a["dur"] <= 1.35:
            reason = "SHORT-GARBLED-TAKE"
        elif len(w1) >= 2 and len(w2) >= 2 and _similar(w1[0], w2[0]) and _similar(w1[1], w2[1]):
            reason = "PREFIX-2"
        elif len(w1) <= 4 and _similar(w1[0], w2[0]):
            reason = "SHORT-RESTART"
        elif _similar(w1[-1], w2[0]) and len(w1[-1]) >= 3:
            reason = "TAIL-HEAD"
        elif len(w1) >= 2 and len(w2) >= 2 and _similar(w1[-2], w2[0]) and _similar(w1[-1], w2[1]):
            reason = "TAIL2-HEAD2"
        if reason:
            flags.append({
                "reason": reason,
                "gap_s": round(b["start"] - a["end"], 3),
                "burst_a": a,
                "burst_b": b,
            })

    return {
        "media": str(media_path),
        "burst_count": len(items),
        "swallowed_words": swallowed,
        "burst_flags": flags,
        "bursts": items,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Kaizen dual-signal stumble & retake detector")
    ap.add_argument("media", help="input video/audio path")
    ap.add_argument("--min-silence", type=float, default=0.22)
    ap.add_argument("--db-thresh", type=float, default=-35.0)
    ap.add_argument("--word-dur-thresh", type=float, default=0.90)
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--language", default="vi")
    ap.add_argument("-o", "--output", default=None, help="optional JSON output path")
    args = ap.parse_args(argv)

    res = analyze_media(
        Path(args.media), args.model, args.language,
        args.min_silence, args.db_thresh, args.word_dur_thresh,
    )
    if args.output:
        Path(args.output).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"=== KAIZEN STUMBLE AUDIT: {res['media']} ===")
    print(f"Signal 1 (Whisper swallowed words >= {args.word_dur_thresh:.2f}s with internal dip): {len(res['swallowed_words'])}")
    for sw in res["swallowed_words"]:
        print(f"  [SWALLOWED-WORD  ] [{sw['start']:6.2f}-{sw['end']:6.2f}] ({sw['dur']:.2f}s) word={sw['word']!r} | {sw['context']}")

    print(f"Signal 2 (Fine silence-split >= {args.min_silence:.2f}s bursts={res['burst_count']}): {len(res['burst_flags'])} flag(s)")
    for f in res["burst_flags"]:
        a, b = f["burst_a"], f["burst_b"]
        print(
            f"  [{f['reason']:16}] B{a['idx']:03d} [{a['start']:6.2f}-{a['end']:6.2f}] \"{a['text']}\""
            f"  --(gap {f['gap_s']:.2f}s)-->  B{b['idx']:03d} [{b['start']:6.2f}-{b['end']:6.2f}] \"{b['text']}\""
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
