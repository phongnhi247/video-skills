#!/usr/bin/env python3
"""
AI Speech Denoising & Studio Enhancement using Resemble Enhance.
Restores missing frequencies, eliminates background noise, and produces studio-grade vocals.
Accelerated on NVIDIA RTX GPU (CUDA 12.4).
"""

import argparse
import os
import pathlib
import site
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Fix Windows pathlib PosixPath error for saved checkpoints
pathlib.PosixPath = pathlib.WindowsPath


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


def main() -> None:
    register_windows_cuda_dlls()
    import torch
    import torchaudio
    from resemble_enhance.enhancer.inference import denoise, enhance

    parser = argparse.ArgumentParser(
        description="Resemble Enhance: AI Vocal Denoising & Studio Enhancement"
    )
    parser.add_argument("input", help="Đường dẫn file video hoặc audio đầu vào")
    parser.add_argument(
        "--output", "-o", help="Đường dẫn file xuất ra (mặc định: <input-stem>-enhanced.<ext>)"
    )
    parser.add_argument(
        "--mode",
        choices=["enhance", "denoise"],
        default="enhance",
        help="Chế độ: enhance (lọc ồn + tái tạo dải tần studio) hoặc denoise (chỉ khử ồn)",
    )
    parser.add_argument(
        "--nfe",
        type=int,
        default=32,
        help="Số bước giải phương trình vi phân (default: 32 cho tốc độ tối ưu)",
    )
    parser.add_argument(
        "--solver",
        choices=["midpoint", "rk4", "euler"],
        default="midpoint",
        help="ODE solver (default: midpoint)",
    )
    parser.add_argument(
        "--lambd",
        type=float,
        default=0.9,
        help="Mức độ can thiệp khôi phục âm thanh [0, 1] (default: 0.9)",
    )
    parser.add_argument(
        "--tau",
        type=float,
        default=0.5,
        help="Nhiệt độ phân phối CDF [0, 1] (default: 0.5)",
    )
    parser.add_argument(
        "--device",
        choices=["cuda", "cpu"],
        default="cuda" if torch.cuda.is_available() else "cpu",
        help="Thiết bị chạy AI (default: cuda nếu có)",
    )

    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"[audio-enhance] Lỗi: Không tìm thấy file {input_path}", file=sys.stderr)
        sys.exit(1)

    is_video = input_path.suffix.lower() in [".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"]
    output_path = (
        Path(args.output).resolve()
        if args.output
        else input_path.with_name(f"{input_path.stem}-enhanced{input_path.suffix}")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"\n[audio-enhance] Đang khởi động Resemble Enhance trên {args.device.upper()}...")
    print(f"[audio-enhance] Input: {input_path.name}")
    print(f"[audio-enhance] Mode: {args.mode} (NFE={args.nfe}, Solver={args.solver}, Lambda={args.lambd})")

    t0 = time.time()

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        raw_wav_path = tmp_path / "raw_audio.wav"
        enhanced_wav_path = tmp_path / "enhanced_audio.wav"

        # 1. Trích xuất âm thanh từ video sang WAV chuẩn 44.1kHz (hoặc copy nếu là file âm thanh)
        print("[audio-enhance] Đang trích xuất luồng âm thanh...", file=sys.stderr)
        extract_cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(input_path),
            "-vn",
            "-ac",
            "1",
            str(raw_wav_path),
        ]
        subprocess.run(extract_cmd, check=True)

        # 2. Nạp âm thanh vào Tensor
        waveform, sr = torchaudio.load(str(raw_wav_path))
        waveform = waveform.mean(dim=0, keepdim=False)  # Đưa về 1D mono

        duration_sec = len(waveform) / sr
        print(f"[audio-enhance] Độ dài âm thanh: {duration_sec:.2f}s (Sample Rate: {sr}Hz)", file=sys.stderr)

        # 3. Chạy Resemble Enhance AI
        print("[audio-enhance] Đang xử lý AI khử ồn và tái tạo giọng nói chuẩn Studio...", file=sys.stderr)
        if args.mode == "denoise":
            enhanced_waveform, new_sr = denoise(
                dwav=waveform,
                sr=sr,
                device=args.device,
            )
        else:
            enhanced_waveform, new_sr = enhance(
                dwav=waveform,
                sr=sr,
                device=args.device,
                nfe=args.nfe,
                solver=args.solver,
                lambd=args.lambd,
                tau=args.tau,
            )

        # Lưu audio đã nâng cấp vào WAV tạm
        if enhanced_waveform.ndim == 1:
            enhanced_waveform = enhanced_waveform.unsqueeze(0)
        torchaudio.save(str(enhanced_wav_path), enhanced_waveform.cpu(), new_sr)

        # 4. Ghép audio đã nâng cấp vào video (hoặc xuất audio trực tiếp)
        if is_video:
            print("[audio-enhance] Đang muxing âm thanh studio vào video gốc...", file=sys.stderr)
            merge_cmd = [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(input_path),
                "-i",
                str(enhanced_wav_path),
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(output_path),
            ]
            subprocess.run(merge_cmd, check=True)
        else:
            shutil.copy2(enhanced_wav_path, output_path)

    elapsed = time.time() - t0
    rtf = elapsed / max(duration_sec, 0.001)
    print(f"[audio-enhance] HOÀN TẤT trong {elapsed:.1f}s (Tốc độ: {1/rtf:.2f}x Realtime)!")
    print(f"[audio-enhance] File xuất: {output_path}\n")


if __name__ == "__main__":
    main()
