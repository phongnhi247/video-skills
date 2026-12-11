#!/usr/bin/env python3
"""
GIAI ĐOẠN 1: XỬ LÝ THÔ VIDEO (ROUGH CUT & BEAUTY ENGINE)

Quy trình tự động hóa 4 bước tối ưu cho video thô:
  1. Lọc câu trùng / vấp (Retake & Stutter Removal): Phát hiện và cắt bỏ triệt để các đoạn nói vấp, quay lại nhiều lần.
  2. Auto-Editor: Gọt sạch toàn bộ khoảng lặng và khoảng nghỉ thở thừa.
  3. AI Resemble Enhance: Khử ồn môi trường, tái tạo dải tần giọng nói chuẩn Studio (44.1kHz).
  4. Beauty & Lighting Polish: Làm mịn da nhẹ tự nhiên, làm trắng sáng da nhẹ, cân bằng tương phản khuôn mặt.

Đầu ra: 1 file video thô sạch hoàn hảo (<name>_clean_raw.mp4), sẵn sàng cho Giai đoạn 2 (Custom).
"""

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Fix Windows console UTF-8
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Fix Windows PosixPath issue for PyTorch checkpoints
pathlib.PosixPath = pathlib.WindowsPath

KIT_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = KIT_DIR.parent
PYTHON_EXE = KIT_DIR / ".venv/Scripts/python.exe"

# Khoảng nghỉ giữ lại (giây) theo dấu câu đứng trước
PAUSE_TARGETS = {".": 0.65, "?": 0.65, "!": 0.65, ",": 0.4}
PAUSE_TARGET_DEFAULT = 0.2
MIN_CUT = 0.35


def print_banner(step_num: int, title: str) -> None:
    print(f"\n{'='*75}")
    print(f">> [BƯỚC {step_num}] {title}")
    print(f"{'='*75}")


def probe_duration(video_path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def build_smooth_join_filtergraph(segments, trans_dur=0.08):
    """
    Xây dựng filtergraph nối mượt Video & Audio:
      - Video: Micro-Dissolve (xfade 80ms ~ 2.4 frames) làm mượt chuyển động đầu/vai.
      - Audio: Micro-Crossfade (acrossfade 80ms S-curve) khử 100% tiếng nổ pop/click.
      - Đồng bộ A/V tuyệt đối (drift < 4ms).
    """
    filter_parts = []
    num_segs = len(segments)

    # 1. Trim từng phân đoạn
    for idx, (t_start, t_end) in enumerate(segments):
        filter_parts.append(
            f"[0:v]trim=start={t_start:.3f}:end={t_end:.3f},setpts=PTS-STARTPTS[v{idx}];"
            f"[0:a]atrim=start={t_start:.3f}:end={t_end:.3f},asetpts=PTS-STARTPTS[a{idx}];"
        )

    # 2. Xâu chuỗi Video xfade
    curr_v = "v0"
    cum_dur = segments[0][1] - segments[0][0]
    for idx in range(1, num_segs):
        seg_dur = segments[idx][1] - segments[idx][0]
        offset = max(0.01, cum_dur - trans_dur)
        next_v = f"v_join{idx}"
        filter_parts.append(
            f"[{curr_v}][v{idx}]xfade=transition=fade:duration={trans_dur:.3f}:offset={offset:.3f}[{next_v}];"
        )
        curr_v = next_v
        cum_dur = cum_dur + seg_dur - trans_dur

    # 3. Xâu chuỗi Audio acrossfade
    curr_a = "a0"
    for idx in range(1, num_segs):
        next_a = f"a_join{idx}"
        filter_parts.append(
            f"[{curr_a}][a{idx}]acrossfade=d={trans_dur:.3f}:c1=qsin:c2=qsin[{next_a}];"
        )
        curr_a = next_a

    filter_str = "".join(filter_parts)
    return filter_str, curr_v, curr_a


def scan_suspects(transcript_path: Path) -> list:
    """Liệt kê điểm nghi trùng trong transcript: cụm lặp, từ đôi, từ kéo dài và khoảng hở lớn."""
    if not transcript_path.is_file():
        return []
    with open(transcript_path, "r", encoding="utf-8") as f:
        words = [w for w in json.load(f).get("words", []) if w.get("type", "word") == "word"]
    norm = [re.sub(r"[^\w]", "", w["text"].lower()) for w in words]
    suspects = []
    covered = set()
    for size in range(8, 2, -1):
        for i in range(len(norm) - size):
            if i in covered:
                continue
            for j in range(i + 1, min(i + 40, len(norm) - size + 1)):
                if norm[i:i + size] == norm[j:j + size]:
                    suspects.append({"start": words[i]["start"], "end": words[j]["start"],
                                     "type": "repeat", "text": " ".join(norm[i:i + size])})
                    covered.update(range(i, i + size))
                    break
    for i in range(len(words) - 1):
        if norm[i] == norm[i + 1]:
            suspects.append({"start": words[i]["start"], "end": words[i + 1]["end"],
                             "type": "double", "text": f"{norm[i]} {norm[i + 1]}"})
        gap = words[i + 1]["start"] - words[i]["end"]
        if gap > 1.2:
            suspects.append({"start": words[i]["end"], "end": words[i + 1]["start"],
                             "type": "gap", "text": f"{norm[i]} | {norm[i + 1]}"})
    for w, n in zip(words, norm):
        if w["end"] - w["start"] > 1.2:
            suspects.append({"start": w["start"], "end": w["end"], "type": "stretched", "text": n})
    return sorted(suspects, key=lambda s: s["start"])


def build_pause_cuts(transcript_path: Path, existing_cuts: list) -> list:
    """Rút khoảng nghỉ quá dài theo dấu câu; bỏ qua nhát cắt < 0.35s để không giật hình."""
    with open(transcript_path, "r", encoding="utf-8") as f:
        words = [w for w in json.load(f).get("words", []) if w.get("type", "word") == "word"]
    pause_cuts = []
    for a, b in zip(words, words[1:]):
        last_char = a["text"].rstrip()[-1:]
        target = PAUSE_TARGETS.get(last_char, PAUSE_TARGET_DEFAULT)
        gap = b["start"] - a["end"]
        if gap - target < MIN_CUT:
            continue
        start = round(a["end"] + target / 2, 3)
        end = round(b["start"] - target / 2, 3)
        if any(c["start"] < end and c["end"] > start for c in existing_cuts):
            continue
        pause_cuts.append({"start": start, "end": end, "category": "Khoảng nghỉ",
                           "reason": f"Rút {gap:.2f}s còn {target}s"})
    return pause_cuts


def write_review_and_stop(detected_json: Path, transcript_path: Path, output_path: Path) -> None:
    """Dừng trước khi cắt: ghi đề xuất để duyệt, chỉ chạy tiếp khi có --cuts-approved."""
    with open(detected_json, "r", encoding="utf-8") as f:
        data = json.load(f)
    for cut in data.get("cuts", []):
        cut.setdefault("decision", "cut")
    data["suspects"] = scan_suspects(transcript_path)
    review_path = output_path.with_suffix(".cuts.review.json")
    with open(review_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("\n>> BẢNG DUYỆT CẮT (chưa cắt gì)")
    for c in data.get("cuts", []):
        print(f"   [{c['decision'].upper()}] {c['start']}s -> {c['end']}s: {c['reason']}")
    print(">> ĐIỂM NGHI TRÙNG TRONG TRANSCRIPT")
    for s in data["suspects"]:
        print(f"   [{s['type']}] {s['start']}s -> {s['end']}s: {s['text']}")
    print(f"\n>> Duyệt file: {review_path}")
    print('>> Đặt "decision": "keep" cho đoạn cần giữ, thêm đoạn bị sót vào "cuts", rồi chạy lại với:')
    print(f'>>   --cuts-approved "{review_path}"')
    sys.exit(0)


def main():
    parser = argparse.ArgumentParser(
        description="Giai đoạn 1: Xử lý video thô (Cắt câu lặp, cắt im lặng, lọc âm thanh Studio, làm mịn da & sáng da)"
    )
    parser.add_argument("input", help="Đường dẫn file video thô (mp4, mov, mkv)")
    parser.add_argument(
        "--output",
        "-o",
        help="Đường dẫn file video thô đã làm sạch (mặc định: output/clean_raw/<input-stem>_clean_raw.mp4)",
    )
    parser.add_argument(
        "--transcript",
        "-t",
        help="Đường dẫn file transcript JSON có sẵn (bỏ qua bước transcribe, tiết kiệm token & tài nguyên)",
    )
    parser.add_argument(
        "--cuts-approved",
        help="File .cuts.review.json đã duyệt. Không có cờ này, script dừng lại sau khi lập bảng duyệt",
    )
    parser.add_argument(
        "--no-retake-cut",
        action="store_true",
        help="Bỏ qua bước phát hiện và cắt câu nói vấp / lặp từ",
    )
    parser.add_argument(
        "--no-silence-cut",
        action="store_true",
        help="Bỏ qua bước cắt khoảng lặng Auto-Editor",
    )
    parser.add_argument(
        "--no-audio-enhance",
        action="store_true",
        help="Bỏ qua bước lọc âm thanh phòng thu Resemble Enhance AI",
    )
    parser.add_argument(
        "--beauty",
        action="store_true",
        help="Tùy chọn: Bật làm mịn da và sáng da (Mặc định: TẮT ở Giai đoạn 1 để giữ hình ảnh gốc sắc nét, chuyển sang Giai đoạn 2 Custom)",
    )
    parser.add_argument(
        "--beauty-smooth",
        type=float,
        default=0.08,
        help="Độ mịn da bilateral sigmaR (mặc định: 0.08)",
    )
    parser.add_argument(
        "--beauty-brightness",
        type=float,
        default=0.03,
        help="Mức tăng sáng da nhẹ (mặc định: 0.03)",
    )

    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"[preprocess-raw] Lỗi: Không tìm thấy file {input_path}", file=sys.stderr)
        sys.exit(1)

    default_out_dir = ROOT_DIR / "output/clean_raw"
    default_out_dir.mkdir(parents=True, exist_ok=True)
    output_path = (
        Path(args.output).resolve()
        if args.output
        else default_out_dir / f"{input_path.stem}_clean_raw.mp4"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print("\n" + "#" * 75)
    print("  🎬 KHỞI ĐỘNG GIAI ĐOẠN 1: XỬ LÝ THÔ VIDEO (ROUGH CUT & BEAUTY ENGINE)")
    print(f"  File đầu vào: {input_path.name}")
    print(f"  File đầu ra : {output_path.name}")
    print("#" * 75)

    total_t0 = time.time()
    orig_dur = probe_duration(input_path)
    print(f">> Thời lượng gốc: {orig_dur:.1f}s")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        current_video = input_path
        pause_handled = False

        # -------------------------------------------------------------
        # 1. BƯỚC 1: CẮT LỌC NÓI VẤP & CÂU LẶP TRÙNG TRIỆT ĐỂ (RETAKES)
        # -------------------------------------------------------------
        if not args.no_retake_cut:
            print_banner(1, "Phát hiện & Cắt lọc câu nói vấp, quay lại nhiều lần (Retakes)")
            transcript_path = (
                Path(args.transcript).resolve()
                if args.transcript
                else input_path.parent / "transcript.json"
            )
            if args.cuts_approved:
                cuts_json = Path(args.cuts_approved).resolve()
                if not cuts_json.is_file():
                    print(f"[preprocess-raw] Lỗi: Không tìm thấy file {cuts_json}", file=sys.stderr)
                    sys.exit(1)
            else:
                retake_script = KIT_DIR / "scripts/detect-retakes.py"
                detected_json = tmp_path / "retake_cuts.json"
                cmd_retake = [
                    str(PYTHON_EXE),
                    str(retake_script),
                    str(current_video),
                    "-o",
                    str(detected_json),
                ]
                if transcript_path.is_file():
                    cmd_retake.extend(["--transcript", str(transcript_path)])
                subprocess.run(cmd_retake)
                if not detected_json.is_file():
                    print("[preprocess-raw] Lỗi: Không tạo được danh sách cắt.", file=sys.stderr)
                    sys.exit(1)
                write_review_and_stop(detected_json, transcript_path, output_path)

            with open(cuts_json, "r", encoding="utf-8") as f:
                retake_data = json.load(f)
            cuts = [c for c in retake_data.get("cuts", []) if c.get("decision") != "keep"]
            if not args.no_silence_cut and transcript_path.is_file():
                pause_cuts = build_pause_cuts(transcript_path, cuts)
                cuts = sorted(cuts + pause_cuts, key=lambda c: c["start"])
                pause_handled = True
                print(f">> Rút {len(pause_cuts)} khoảng nghỉ quá dài theo dấu câu, giữ nguyên các chỗ nghỉ còn lại.")
            retake_data["total_cut_duration"] = round(sum(c["end"] - c["start"] for c in cuts), 2)
            if retake_data:
                if cuts:
                    print(f">> Phát hiện {len(cuts)} đoạn cần cắt bỏ:")
                    for c in cuts:
                        print(f"   * [{c['start']}s -> {c['end']}s]: {c['category']} ({c['reason']})")
                    
                    # Tính toán danh sách phân đoạn giữ lại (kept segments)
                    curr_dur = probe_duration(current_video)
                    sorted_cuts = sorted(cuts, key=lambda c: c["start"])
                    kept_segments = []
                    curr_t = 0.0
                    for c in sorted_cuts:
                        c_start = max(0.0, c["start"])
                        c_end = min(curr_dur, c["end"])
                        if c_start > curr_t + 0.15:
                            kept_segments.append((curr_t, c_start))
                        curr_t = max(curr_t, c_end)
                    if curr_t < curr_dur - 0.15:
                        kept_segments.append((curr_t, curr_dur))

                    retake_filtered = tmp_path / "step1_retake_cut.mp4"
                    
                    if len(kept_segments) > 1:
                        print(f">> Nối mượt {len(kept_segments)} phân đoạn với Audio Crossfade + Video Micro-Dissolve (80ms)...")
                        filter_str, final_v, final_a = build_smooth_join_filtergraph(kept_segments, trans_dur=0.08)
                        cmd_apply_cuts = [
                            "ffmpeg",
                            "-y",
                            "-v",
                            "error",
                            "-i",
                            str(current_video),
                            "-filter_complex",
                            filter_str,
                            "-map",
                            f"[{final_v}]",
                            "-map",
                            f"[{final_a}]",
                            "-c:v",
                            "libx264",
                            "-preset",
                            "veryfast",
                            "-crf",
                            "18",
                            "-c:a",
                            "aac",
                            "-b:a",
                            "192k",
                            str(retake_filtered),
                        ]
                    elif len(kept_segments) == 1:
                        t0_seg, t1_seg = kept_segments[0]
                        cmd_apply_cuts = [
                            "ffmpeg",
                            "-y",
                            "-v",
                            "error",
                            "-ss",
                            f"{t0_seg:.3f}",
                            "-to",
                            f"{t1_seg:.3f}",
                            "-i",
                            str(current_video),
                            "-c:v",
                            "libx264",
                            "-preset",
                            "veryfast",
                            "-crf",
                            "18",
                            "-c:a",
                            "aac",
                            "-b:a",
                            "192k",
                            str(retake_filtered),
                        ]
                    else:
                        retake_filtered = current_video

                    if retake_filtered != current_video:
                        subprocess.run(cmd_apply_cuts, check=True)
                    
                    if retake_filtered.is_file():
                        current_video = retake_filtered
                        dur_after = probe_duration(current_video)
                        print(f">> Đã loại bỏ thành công {retake_data.get('total_cut_duration', 0)}s câu lỗi (Khoảng nối đã được làm mượt hoàn hảo)! Thời lượng còn: {dur_after:.1f}s")
                else:
                    print(">> Tuyệt vời! Không phát hiện câu nói vấp hoặc lặp lại nào.")
        else:
            print("\n>> [Bỏ qua Bước 1] Không chạy phát hiện nói vấp (--no-retake-cut).")

        # -------------------------------------------------------------
        # 2. BƯỚC 2: CẮT LỌC KHOẢNG LẶNG & KHOẢNG THỞ (AUTO-EDITOR)
        # -------------------------------------------------------------
        if pause_handled:
            print("\n>> [Bỏ qua Bước 2] Khoảng nghỉ đã được xử lý theo dấu câu ở Bước 1.")
        elif not args.no_silence_cut:
            print_banner(2, "Cắt sạch khoảng lặng & khoảng thở dài (Auto-Editor)")
            silence_script = KIT_DIR / "scripts/auto-cut-silence.py"
            silenced_video = tmp_path / "step2_silenced.mp4"
            cmd_silence = [
                str(PYTHON_EXE),
                str(silence_script),
                str(current_video),
                "-o",
                str(silenced_video),
                "--threshold",
                "4%",
                "--margin",
                "0.2s",
            ]
            t0 = time.time()
            res = subprocess.run(cmd_silence)
            if res.returncode == 0 and silenced_video.is_file():
                current_video = silenced_video
                dur_silence = probe_duration(current_video)
                print(f">> Gọt sạch khoảng lặng xong trong {time.time() - t0:.1f}s. Thời lượng còn: {dur_silence:.1f}s")
            else:
                print(">> [Cảnh báo] Auto-editor thất bại, giữ video hiện tại.")
        else:
            print("\n>> [Bỏ qua Bước 2] Không chạy cắt khoảng lặng (--no-silence-cut).")

        # -------------------------------------------------------------
        # 3. BƯỚC 3: LỌC ÂM THANH CHUẨN STUDIO VỚI RESEMBLE ENHANCE AI
        # -------------------------------------------------------------
        if not args.no_audio_enhance:
            print_banner(3, "Khử ồn & Tái tạo giọng nói Studio (Resemble Enhance AI)")
            enhanced_video = tmp_path / "step3_enhanced.mp4"
            audio_script = KIT_DIR / "scripts/audio-enhance.py"
            cmd_enhance = [
                str(PYTHON_EXE),
                str(audio_script),
                str(current_video),
                "-o",
                str(enhanced_video),
                "--mode",
                "enhance",
                "--nfe",
                "32",
                "--lambd",
                "0.9",
            ]
            t0 = time.time()
            res = subprocess.run(cmd_enhance)
            if res.returncode == 0 and enhanced_video.is_file():
                current_video = enhanced_video
                print(f">> Hoàn thành khử ồn & nâng cấp giọng nói trong {time.time() - t0:.1f}s")
            else:
                print(">> [Cảnh báo] Lọc âm thanh thất bại, giữ âm thanh hiện tại.")
        else:
            print("\n>> [Bỏ qua Bước 3] Không chạy Resemble Enhance (--no-audio-enhance).")

        # -------------------------------------------------------------
        # 4. BƯỚC 4: HÌNH ẢNH & ĐỘ NÉT CAMERA (MẶC ĐỊNH: GIỮ NGUYÊN BẢN GỐC SẮC NÉT)
        # -------------------------------------------------------------
        if args.beauty:
            print_banner(4, "Chỉnh ánh sáng & Làm mịn da CapCut-style (Tùy chọn)")
            vf_filters = [
                "smartblur=lr=2.2:ls=-0.6:lt=-6",
                "cas=0.45",
                "eq=gamma=1.04:contrast=1.02:saturation=1.02",
            ]
            vf_str = ",".join(vf_filters)

            cmd_beauty = [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(current_video),
                "-vf",
                vf_str,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                str(output_path),
            ]
            t0 = time.time()
            subprocess.run(cmd_beauty, check=True)
            print(f">> Xử lý làm mịn da hoàn tất trong {time.time() - t0:.1f}s")
        else:
            print_banner(4, "Bảo toàn hình ảnh gốc sắc nét 100% của máy quay (Không làm mờ da)")
            shutil.copy2(current_video, output_path)
            print(f">> Đã copy trực tiếp video thô giữ nguyên vẹn độ sắc nét gốc vào: {output_path.name}")

    final_dur = probe_duration(output_path)
    total_time = time.time() - total_t0

    print("\n" + "=" * 75)
    print("  🎉 HOÀN THÀNH GIAI ĐOẠN 1: VIDEO THÔ ĐÃ LÀM SẠCH HOÀN TOÀN!")
    print(f"  * File xuất       : {output_path}")
    print(f"  * Thời lượng ban đầu: {orig_dur:.1f}s")
    print(f"  * Thời lượng sau cắt: {final_dur:.1f}s (Tiết kiệm: {orig_dur - final_dur:.1f}s / {((orig_dur - final_dur)/orig_dur)*100:.1f}%)")
    print(f"  * Tổng thời gian render: {total_time:.1f}s ({total_time/60:.1f} phút)")
    print("=" * 75 + "\n")


if __name__ == "__main__":
    main()
