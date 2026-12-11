#!/usr/bin/env python3
"""
Local talking-head video background removal using RobustVideoMatting (RVM) ONNX.
- Uses static .onnx graph via Microsoft ONNX Runtime (no Python pickle execution).
- Preserves temporal recurrent states (r1..r4) across frames for flicker-free hair/shoulder edges.
- Encodes directly to transparent VP9 WebM (yuva420p) for layering in HyperFrames.
"""

import argparse
import hashlib
import json
import os
import site
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
RVM_MODEL_URL = "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx"
RVM_MODEL_SHA256 = "88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828"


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


def verify_sha256(path: Path) -> bool:
    return hashlib.sha256(path.read_bytes()).hexdigest() == RVM_MODEL_SHA256


def ensure_model(model_path: Path) -> Path:
    if model_path.is_file() and verify_sha256(model_path):
        return model_path
    model_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[remove-bg] Downloading RVM ONNX model to {model_path} ...", file=sys.stderr)
    tmp_path = model_path.with_suffix(".onnx.tmp")
    req = urllib.request.Request(RVM_MODEL_URL, headers={"User-Agent": "herk-edit-kit/2.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    if hashlib.sha256(data).hexdigest() != RVM_MODEL_SHA256:
        raise RuntimeError("SHA-256 mismatch on downloaded RVM ONNX model")
    tmp_path.write_bytes(data)
    tmp_path.replace(model_path)
    return model_path


def probe_video(video_path: Path) -> tuple[int, int, str, int]:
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
    num, den = (int(x) for x in fps_str.split("/")) if "/" in fps_str else (int(float(fps_str)), 1)
    fps = num / max(den, 1)
    nb_frames = int(stream.get("nb_frames") or 0)
    if nb_frames <= 0:
        dur = float(info.get("format", {}).get("duration") or 0.0)
        nb_frames = int(round(dur * fps))
    return w, h, fps_str, nb_frames


def main() -> None:
    register_windows_cuda_dlls()
    import onnxruntime as ort

    parser = argparse.ArgumentParser(description="Talking-head video background removal (RVM ONNX -> VP9 Alpha WebM)")
    parser.add_argument("input", help="Input video path")
    parser.add_argument("--output", "-o", help="Output path (default: <input-stem>-alpha.webm)")
    parser.add_argument("--downsample", type=float, default=None, help="RVM downsample ratio (default: auto from resolution)")
    parser.add_argument("--crf", type=int, default=24, help="VP9 CRF quality 15-35 (default: 24)")
    parser.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto", help="Execution provider")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"Error: input video not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output).resolve() if args.output else input_path.with_name(f"{input_path.stem}-alpha.webm")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    root_dir = Path(__file__).resolve().parent.parent
    model_path = ensure_model(root_dir / "models" / "rvm_mobilenetv3_fp32.onnx")
    available = ort.get_available_providers()
    if args.device == "cuda" or (args.device == "auto" and "CUDAExecutionProvider" in available):
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
    else:
        providers = ["CPUExecutionProvider"]

    sess_opts = ort.SessionOptions()
    sess_opts.log_severity_level = 3
    sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    session = ort.InferenceSession(str(model_path), sess_options=sess_opts, providers=providers)
    active_provider = session.get_providers()[0]

    width, height, fps_str, total_frames = probe_video(input_path)
    downsample = args.downsample if args.downsample else round(min(512.0 / max(width, height), 1.0), 3)
    print(
        f"[remove-bg] {width}x{height} @ {fps_str} fps | downsample={downsample} | provider={active_provider}",
        file=sys.stderr,
    )

    decode_cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(input_path),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    encode_cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        f"{width}x{height}",
        "-r",
        fps_str,
        "-i",
        "-",
        "-i",
        str(input_path),
        "-map",
        "0:v:0",
        "-map",
        "1:a?",
        "-c:v",
        "libvpx-vp9",
        "-pix_fmt",
        "yuva420p",
        "-b:v",
        "0",
        "-crf",
        str(args.crf),
        "-deadline",
        "good",
        "-cpu-used",
        "4",
        "-row-mt",
        "1",
        "-auto-alt-ref",
        "0",
        "-c:a",
        "libopus",
        "-b:a",
        "128k",
        "-shortest",
        str(output_path),
    ]

    frame_bytes = width * height * 3
    rec = [np.zeros([1, 1, 1, 1], dtype=np.float32) for _ in range(4)]
    ds_tensor = np.array([downsample], dtype=np.float32)

    decoder = subprocess.Popen(decode_cmd, stdout=subprocess.PIPE)
    encoder = subprocess.Popen(encode_cmd, stdin=subprocess.PIPE)

    frame_idx = 0
    try:
        while True:
            raw = decoder.stdout.read(frame_bytes) if decoder.stdout else b""
            if len(raw) < frame_bytes:
                break
            rgb = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3)
            src = np.transpose(rgb, (2, 0, 1))[np.newaxis, :, :, :].astype(np.float32) / 255.0

            fgr, pha, *rec = session.run(
                None,
                {
                    "src": src,
                    "r1i": rec[0],
                    "r2i": rec[1],
                    "r3i": rec[2],
                    "r4i": rec[3],
                    "downsample_ratio": ds_tensor,
                },
            )

            alpha = np.clip(pha[0, 0] * 255.0, 0, 255).astype(np.uint8)
            fg_rgb = np.clip(np.transpose(fgr[0], (1, 2, 0)) * 255.0, 0, 255).astype(np.uint8)
            rgba = np.dstack((fg_rgb, alpha))
            if encoder.stdin:
                encoder.stdin.write(rgba.tobytes())
            frame_idx += 1
    finally:
        if decoder.stdout:
            decoder.stdout.close()
        if encoder.stdin:
            encoder.stdin.close()
        decoder.wait()
        enc_code = encoder.wait()

    if enc_code != 0:
        print(f"Error: ffmpeg VP9 alpha encoding exited with code {enc_code}", file=sys.stderr)
        sys.exit(enc_code)

    print(f"[remove-bg] ok | {frame_idx} frames | provider={active_provider} | {output_path}")


if __name__ == "__main__":
    main()
