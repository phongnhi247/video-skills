#!/usr/bin/env python3
"""
SOTA Video & Image Background Removal using BiRefNet (via rembg ONNX Runtime).
Next-generation AI matting replacing RobustVideoMatting (RVM).
Outputs transparent VP9 WebM (yuva420p) with alpha channel for Remotion & HyperFrames.
Accelerated by NVIDIA CUDA Execution Provider.
"""

import argparse
import json
import os
import site
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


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


def probe_video(video_path: Path) -> tuple[int, int, float, int]:
    """Lấy thông tin width, height, fps, tổng số frames của video."""
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(res.stdout)
    stream = info["streams"][0]
    w = int(stream["width"])
    h = int(stream["height"])
    fps_str = stream.get("r_frame_rate", "30/1")
    if "/" in fps_str:
        num, den = (int(x) for x in fps_str.split("/"))
        fps = num / max(den, 1)
    else:
        fps = float(fps_str)

    nb_frames = int(stream.get("nb_frames") or 0)
    if nb_frames <= 0:
        dur = float(info.get("format", {}).get("duration") or 0.0)
        nb_frames = int(round(dur * fps))
    return w, h, fps, nb_frames


def main() -> None:
    register_windows_cuda_dlls()
    import rembg

    parser = argparse.ArgumentParser(
        description="SOTA AI Matting with BiRefNet (rembg) -> Transparent WebM"
    )
    parser.add_argument("input", help="Path to input video or image")
    parser.add_argument(
        "--output", "-o", help="Output path (default: <input-stem>-alpha.webm)"
    )
    parser.add_argument(
        "--model",
        default="birefnet-portrait",
        choices=["birefnet-portrait", "birefnet-general", "u2net_human_seg", "isnet-general-use"],
        help="BiRefNet / Rembg model name (default: birefnet-portrait)",
    )
    parser.add_argument(
        "--max-dim",
        type=int,
        default=1080,
        help="Downscale max dimension for faster processing (0 to disable)",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=0,
        help="Override output FPS (default: keep source fps)",
    )

    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"[birefnet] Lỗi: Không tìm thấy file {input_path}", file=sys.stderr)
        sys.exit(1)

    # Khởi tạo rembg Session với ONNX Runtime CUDA provider
    providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
    print(
        f"[birefnet] Đang nạp mô hình BiRefNet '{args.model}' (CUDA GPU)...",
        file=sys.stderr,
    )
    session = rembg.new_session(args.model, providers=providers)
    print(f"[birefnet] Mô hình đã sẵn sàng!", file=sys.stderr)

    # Xử lý nếu là ảnh đơn
    suffix = input_path.suffix.lower()
    if suffix in [".png", ".jpg", ".jpeg", ".webp"]:
        output_path = (
            Path(args.output).resolve()
            if args.output
            else input_path.with_name(f"{input_path.stem}-alpha.png")
        )
        print(f"[birefnet] Đang tách nền ảnh...", file=sys.stderr)
        inp_img = Image.open(input_path)
        out_img = rembg.remove(inp_img, session=session)
        out_img.save(output_path)
        print(f"[birefnet] Đã xuất ảnh trong suốt vào: {output_path}")
        return

    # Xử lý video
    output_path = (
        Path(args.output).resolve()
        if args.output
        else input_path.with_name(f"{input_path.stem}-alpha.webm")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    w, h, orig_fps, total_frames = probe_video(input_path)
    fps = args.fps if args.fps > 0 else orig_fps

    # Scale dimension nếu cần tối ưu tốc độ
    target_w, target_h = w, h
    if args.max_dim > 0 and max(w, h) > args.max_dim:
        scale = args.max_dim / max(w, h)
        target_w = int(round(w * scale / 2) * 2)
        target_h = int(round(h * scale / 2) * 2)

    print(
        f"[birefnet] Bắt đầu tách nền video: {w}x{h} -> {target_w}x{target_h} @ {fps:.2f}fps ({total_frames} frames)",
        file=sys.stderr,
    )

    # 1. Pipeline FFmpeg đọc frames thô (rawvideo RGB24)
    ffmpeg_reader_cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(input_path),
        "-vf",
        f"scale={target_w}:{target_h}",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    reader_proc = subprocess.Popen(
        ffmpeg_reader_cmd, stdout=subprocess.PIPE, bufsize=10**8
    )

    # 2. Pipeline FFmpeg ghi video WebM VP9 trong suốt (yuva420p) kèm âm thanh gốc
    ffmpeg_writer_cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        f"{target_w}x{target_h}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(input_path),  # Lấy audio từ file gốc
        "-map",
        "0:v",
        "-map",
        "1:a?",
        "-c:v",
        "libvpx-vp9",
        "-pix_fmt",
        "yuva420p",
        "-b:v",
        "0",
        "-crf",
        "28",
        "-deadline",
        "realtime",
        "-cpu-used",
        "5",
        "-c:a",
        "libopus",
        "-b:a",
        "128k",
        str(output_path),
    ]
    writer_proc = subprocess.Popen(ffmpeg_writer_cmd, stdin=subprocess.PIPE)

    frame_bytes_in = target_w * target_h * 3
    frame_idx = 0
    t0 = time.time()

    try:
        while True:
            raw_frame = reader_proc.stdout.read(frame_bytes_in)
            if not raw_frame or len(raw_frame) < frame_bytes_in:
                break

            # Convert RGB raw bytes sang PIL Image
            img = Image.frombytes("RGB", (target_w, target_h), raw_frame)

            # Tách nền bằng BiRefNet SOTA
            out_img = rembg.remove(img, session=session, only_mask=False)

            # Gửi frame RGBA vào FFmpeg encoder
            writer_proc.stdin.write(out_img.tobytes())

            frame_idx += 1
            if frame_idx % 30 == 0 or frame_idx == total_frames:
                elapsed = time.time() - t0
                speed = frame_idx / max(elapsed, 0.001)
                percent = (frame_idx / total_frames * 100) if total_frames > 0 else 0
                print(
                    f"\r[birefnet] Tiến độ: {frame_idx}/{total_frames} ({percent:.1f}%) | Tốc độ: {speed:.1f} fps",
                    end="",
                    file=sys.stderr,
                )
    finally:
        reader_proc.stdout.close()
        reader_proc.wait()
        if writer_proc.stdin:
            writer_proc.stdin.close()
        writer_proc.wait()

    total_time = time.time() - t0
    print(
        f"\n[birefnet] HOÀN TẤT! Đã xuất video trong suốt: {output_path} (Thời gian: {total_time:.1f}s)",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
