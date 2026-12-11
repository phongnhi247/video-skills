#!/usr/bin/env python3
"""
Studio-grade AI Voice Enhancement and Denoising for herk-edit-kit using Resemble Enhance.
- Runs locally on GPU (NVIDIA CUDA) or CPU fallback.
- Dual Mode:
    1. Denoise Only (--denoise-only): Fast, removes background hum, fan, AC without changing voice timbre.
    2. Full Enhance: Bandwidth extension (44.1kHz studio mic) + dereverb + vocal polish.
- Supports direct Audio (.wav, .mp3, .m4a, .flac) or Video (.mp4, .mov, .mkv, .webm).
- For video inputs: Extracts audio -> AI enhances -> Muxes back with original video stream (lossless video copy).
"""

import argparse
import os
import shutil
import site
import subprocess
import sys
import tempfile
from pathlib import Path

# Fix Windows CUDA DLL path if needed
def register_windows_cuda_dlls() -> None:
    if os.name != "nt" or not hasattr(os, "add_dll_directory"):
        return
    for base in site.getsitepackages() + [site.getusersitepackages()]:
        if not base:
            continue
        nvidia_root = Path(base) / "nvidia"
        if nvidia_root.is_dir():
            for bin_dir in nvidia_root.glob("*/bin"):
                if bin_dir.is_dir():
                    try:
                        os.add_dll_directory(str(bin_dir))
                        os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
                    except OSError:
                        pass

register_windows_cuda_dlls()

# Fix Windows pathlib.PosixPath incompatibility in pickled/yaml checkpoints
import pathlib
if os.name == "nt":
    pathlib.PosixPath = pathlib.WindowsPath

import soundfile as sf
import torch
import torchaudio

# Try import resemble-enhance inference
try:
    from resemble_enhance.enhancer.inference import denoise, enhance
except ImportError as e:
    print(f"[enhance-voice] Error importing resemble_enhance: {e}", file=sys.stderr)
    print("[enhance-voice] Please ensure resemble-enhance dependencies are installed in .venv.", file=sys.stderr)
    sys.exit(1)


VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".flv"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}


def get_device() -> str:
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        print(f"[enhance-voice] Using GPU: {gpu_name} (CUDA)", file=sys.stderr)
        return "cuda"
    print("[enhance-voice] CUDA not available, using CPU fallback (may be slower)", file=sys.stderr)
    return "cpu"


def extract_audio_from_video(video_path: Path, output_wav: Path) -> None:
    print(f"[enhance-voice] Extracting audio from video: {video_path.name} ...", file=sys.stderr)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "44100",
        "-ac", "1",
        str(output_wav)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def replace_audio_in_video(original_video: Path, enhanced_wav: Path, output_video: Path) -> None:
    print(f"[enhance-voice] Muxing enhanced audio into video: {output_video.name} ...", file=sys.stderr)
    output_video.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(original_video),
        "-i", str(enhanced_wav),
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "320k",
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-shortest",
        str(output_video)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def process_audio(
    input_wav_path: Path,
    output_wav_path: Path,
    device: str,
    denoise_only: bool = False,
    solver: str = "midpoint",
    nfe: int = 32,
    tau: float = 0.5,
    lambd: float = 0.9,
) -> None:
    print(f"[enhance-voice] Loading audio: {input_wav_path} ...", file=sys.stderr)
    dwav, sr = torchaudio.load(str(input_wav_path))

    # Convert to mono if stereo
    if dwav.shape[0] > 1:
        dwav = dwav.mean(dim=0, keepdim=True)
    dwav = dwav.squeeze(0)

    total_duration_sec = len(dwav) / sr
    print(f"[enhance-voice] Audio duration: {total_duration_sec:.2f}s, sample rate: {sr}Hz", file=sys.stderr)

    if denoise_only:
        print("[enhance-voice] Running Denoise Only mode ...", file=sys.stderr)
        wav_out, new_sr = denoise(dwav, sr, device=device)
    else:
        print(f"[enhance-voice] Running Studio Enhance mode (solver={solver}, nfe={nfe}, lambd={lambd}, tau={tau}) ...", file=sys.stderr)
        wav_out, new_sr = enhance(
            dwav,
            sr,
            device=device,
            nfe=nfe,
            solver=solver,
            lambd=lambd,
            tau=tau,
        )

    output_wav_path.parent.mkdir(parents=True, exist_ok=True)
    wav_numpy = wav_out.cpu().numpy()
    sf.write(str(output_wav_path), wav_numpy, new_sr, subtype="PCM_16")
    print(f"[enhance-voice] Saved enhanced audio ({new_sr}Hz) -> {output_wav_path}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="AI Studio Voice Enhancement for herk-edit-kit")
    parser.add_argument("--input", "-i", type=Path, required=True, help="Input video or audio file")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Output destination file")
    parser.add_argument("--denoise-only", action="store_true", help="Only run fast denoiser without full studio harmonic reconstruction")
    parser.add_argument("--solver", type=str, default="midpoint", choices=["midpoint", "rk4", "euler"], help="ODE solver (midpoint is balanced, rk4 is highest quality)")
    parser.add_argument("--nfe", type=int, default=32, help="Number of function evaluation steps (default: 32)")
    parser.add_argument("--lambd", type=float, default=0.9, help="Denoising strength inside enhancer (0.0 to 1.0, default: 0.9)")
    parser.add_argument("--tau", type=float, default=0.5, help="CFM prior temperature (0.0 to 1.0, default: 0.5)")

    args = parser.parse_args()

    input_path = args.input.resolve()
    if not input_path.is_file():
        print(f"[enhance-voice] Error: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    suffix = input_path.suffix.lower()
    is_video = suffix in VIDEO_EXTS

    # Determine default output path if not given
    if args.output:
        output_path = args.output.resolve()
    else:
        if is_video:
            output_path = input_path.parent / f"{input_path.stem}-enhanced{input_path.suffix}"
        else:
            output_path = input_path.parent / f"{input_path.stem}-enhanced.wav"

    device = get_device()

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = Path(tmp_dir)

        if is_video:
            extracted_wav = tmp_dir_path / "extracted.wav"
            enhanced_wav = tmp_dir_path / "enhanced.wav"

            extract_audio_from_video(input_path, extracted_wav)
            process_audio(
                extracted_wav,
                enhanced_wav,
                device=device,
                denoise_only=args.denoise_only,
                solver=args.solver,
                nfe=args.nfe,
                tau=args.tau,
                lambd=args.lambd,
            )
            replace_audio_in_video(input_path, enhanced_wav, output_path)
            print(f"\n[enhance-voice] SUCCESS! Enhanced video saved to: {output_path}")
        else:
            process_audio(
                input_path,
                output_path,
                device=device,
                denoise_only=args.denoise_only,
                solver=args.solver,
                nfe=args.nfe,
                tau=args.tau,
                lambd=args.lambd,
            )
            print(f"\n[enhance-voice] SUCCESS! Enhanced audio saved to: {output_path}")


if __name__ == "__main__":
    main()
