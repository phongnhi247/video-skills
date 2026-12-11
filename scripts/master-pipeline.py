#!/usr/bin/env python3
"""
MASTER VIDEO PRODUCTION PIPELINE
Automated End-to-End Talking-Head Video Engine:
1. Auto-Editor: Automatic Silence Removal & Audio Trimming
2. WhisperX: GPU-Accelerated Transcription & Phoneme-Level Forced Alignment
3. BiRefNet (rembg): SOTA Portrait Matting -> Transparent VP9 WebM (Optional)
4. Remotion Studio: React Video Compositor -> 4K/FHD Final Render
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

KIT_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = KIT_DIR.parent
PYTHON_EXE = KIT_DIR / ".venv/Scripts/python.exe"
REMOTION_DIR = ROOT_DIR / "remotion-studio"
REMOTION_CMD = REMOTION_DIR / "node_modules/.bin/remotion.cmd"


def run_step(step_name: str, cmd: list[str]) -> None:
    print(f"\n{'='*70}")
    print(f">> [BƯỚC] {step_name}")
    print(f">> Lệnh: {' '.join(str(c) for c in cmd)}")
    print(f"{'='*70}")
    t0 = time.time()
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print(f"\n[LỖI] Bước '{step_name}' thất bại với mã lỗi {res.returncode}", file=sys.stderr)
        sys.exit(res.returncode)
    print(f">> Hoàn thành '{step_name}' trong {time.time() - t0:.1f}s\n")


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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Master Video Pipeline: Auto-editor -> WhisperX -> BiRefNet -> Remotion"
    )
    parser.add_argument("input", help="Đường dẫn video đầu vào (mp4, mov, mkv)")
    parser.add_argument(
        "--output-dir",
        "-o",
        default=str(ROOT_DIR / "output" / "master_renders"),
        help="Thư mục xuất thành phẩm",
    )
    parser.add_argument(
        "--title",
        default="Tự động hóa Video với AI",
        help="Tiêu đề hiển thị trên video",
    )
    parser.add_argument(
        "--badge",
        default="AI VIDEO ENGINE",
        help="Nhãn huy hiệu góc trên video",
    )
    parser.add_argument(
        "--language",
        "-l",
        default="vi",
        help="Ngôn ngữ phụ đề (vi hoặc en)",
    )
    parser.add_argument(
        "--whisper-model",
        default="small",
        help="Mô hình WhisperX: tiny, base, small, medium (default: small)",
    )
    parser.add_argument(
        "--enhance-audio",
        action="store_true",
        help="Bật khử ồn & tái tạo giọng nói Studio bằng Resemble Enhance AI",
    )
    parser.add_argument(
        "--remove-bg",
        action="store_true",
        help="Bật tách nền chân dung BiRefNet SOTA (yêu cầu thêm thời gian xử lý)",
    )
    parser.add_argument(
        "--skip-silence-cut",
        action="store_true",
        help="Bỏ qua bước cắt khoảng lặng nếu video đã được cắt trước đó",
    )
    parser.add_argument(
        "--skip-render",
        action="store_true",
        help="Chỉ xuất assets (audio cut, whisperx json, webm) mà không render Remotion",
    )

    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"[master-pipeline] Lỗi: Không tìm thấy file {input_path}", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = input_path.stem

    # Đường dẫn các file trung gian
    enhanced_video_path = out_dir / f"{stem}_enhanced.mp4"
    cut_video_path = out_dir / f"{stem}_cut.mp4"
    whisper_json_path = out_dir / f"{stem}_transcript.json"
    alpha_webm_path = out_dir / f"{stem}_alpha.webm"
    final_video_path = out_dir / f"{stem}_final.mp4"

    current_video = input_path

    # 0. BƯỚC 0: TÁI TẠO ÂM THANH PHÒNG THU (RESEMBLE ENHANCE AI)
    if args.enhance_audio:
        enhance_script = KIT_DIR / "scripts/audio-enhance.py"
        run_step(
            "0. Khử ồn & Tái tạo giọng nói Studio (Resemble Enhance AI)",
            [
                str(PYTHON_EXE),
                str(enhance_script),
                str(current_video),
                "-o",
                str(enhanced_video_path),
            ],
        )
        current_video = enhanced_video_path

    # 1. BƯỚC 1: LỌC KHOẢNG LẶNG (AUTO-EDITOR)
    if not args.skip_silence_cut:
        cut_script = KIT_DIR / "scripts/auto-cut-silence.py"
        run_step(
            "1. Lọc khoảng lặng với Auto-Editor",
            [
                str(PYTHON_EXE),
                str(cut_script),
                str(current_video),
                "-o",
                str(cut_video_path),
            ],
        )
        current_video = cut_video_path
    else:
        print("\n>> Bỏ qua bước cắt khoảng lặng theo yêu cầu (--skip-silence-cut).")

    # 2. BƯỚC 2: NHẬN DIỆN & ALIGN ÂM VỊ (WHISPERX)
    whisper_script = KIT_DIR / "scripts/transcribe-whisperx.py"
    run_step(
        "2. Nhận diện giọng nói & Căn chỉnh Karaoke mili-giây (WhisperX)",
        [
            str(PYTHON_EXE),
            str(whisper_script),
            str(current_video),
            "-o",
            str(whisper_json_path),
            "--model",
            args.whisper_model,
            "--language",
            args.language,
        ],
    )

    # 3. BƯỚC 3: TÁCH NỀN BIREFNET (TÙY CHỌN)
    has_alpha = False
    if args.remove_bg:
        birefnet_script = KIT_DIR / "scripts/remove-bg-birefnet.py"
        run_step(
            "3. Tách nền video người nói (BiRefNet SOTA)",
            [
                str(PYTHON_EXE),
                str(birefnet_script),
                str(current_video),
                "-o",
                str(alpha_webm_path),
            ],
        )
        has_alpha = True

    # 4. BƯỚC 4: RENDER VIDEO HOÀN CHỈNH VỚI REMOTION
    if not args.skip_render:
        # Đọc dữ liệu phụ đề từ WhisperX JSON
        with open(whisper_json_path, "r", encoding="utf-8") as f:
            transcript_data = json.load(f)

        duration_sec = probe_duration(current_video)
        duration_frames = max(int(round(duration_sec * 30)), 30)

        # Copy video vào thư mục public của remotion-studio để staticFile nạp được
        public_dir = REMOTION_DIR / "public"
        public_dir.mkdir(exist_ok=True)

        rel_video_name = f"video_{int(time.time())}.mp4"
        shutil.copy2(current_video, public_dir / rel_video_name)

        rel_alpha_name = None
        if has_alpha and alpha_webm_path.is_file():
            rel_alpha_name = f"alpha_{int(time.time())}.webm"
            shutil.copy2(alpha_webm_path, public_dir / rel_alpha_name)

        props = {
            "title": args.title,
            "badge": args.badge,
            "videoSrc": rel_video_name,
            "transparentSpeakerSrc": rel_alpha_name,
            "subtitles": transcript_data.get("segments", []),
        }

        props_file = out_dir / "remotion_props.json"
        props_file.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

        render_cmd = [
            str(REMOTION_CMD),
            "render",
            "src/index.ts",
            "MainVideo",
            str(final_video_path),
            f"--props={str(props_file)}",
            f"--frames=0-{duration_frames - 1}",
        ]

        print(f"\n>> Đang render video {duration_sec:.1f}s ({duration_frames} frames) bằng Remotion...")
        subprocess.run(render_cmd, cwd=str(REMOTION_DIR), check=True)

        print(f"\n{'*'*70}")
        print(f">> THÀNH CÔNG RỰC RỠ! VIDEO THÀNH PHẨM ĐÃ SẴN SÀNG TẠI:")
        print(f">> {final_video_path}")
        print(f"{'*'*70}\n")


if __name__ == "__main__":
    main()
