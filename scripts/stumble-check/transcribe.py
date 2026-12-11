#!/usr/bin/env python3
"""Vietnamese transcription (faster-whisper) that works around the `av` v19 path bug by
feeding a float32 NumPy array decoded through ffmpeg. Writes segment-level JSON:
[{"start": 0.27, "end": 10.67, "text": "..."}]. Needs: pip install faster-whisper
(optional dependency, see requirements-optional.txt)."""
from __future__ import annotations

import argparse
import json
import os
import site
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline_common as pc  # noqa: E402


def register_windows_cuda_dlls() -> None:
    if os.name != "nt" or not hasattr(os, "add_dll_directory"):
        return
    for base in site.getsitepackages() + [site.getusersitepackages()]:
        root = Path(base) / "nvidia" if base else None
        if root and root.is_dir():
            for bin_dir in root.glob("*/bin"):
                try:
                    os.add_dll_directory(str(bin_dir))
                    os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
                except OSError:
                    pass


def decode_audio_16k(path: Path, clip_seconds: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path)]
    if clip_seconds:
        cmd += ["-t", str(clip_seconds)]
    cmd += ["-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    import subprocess

    res = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def transcribe(video: Path, out_json: Path, model_name: str = "large-v3-turbo", language: str = "vi",
               clip_seconds: float | None = None) -> list[dict]:
    register_windows_cuda_dlls()
    try:
        import ctranslate2
        from faster_whisper import WhisperModel
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise pc.PipelineError("faster-whisper is not installed: pip install -r requirements-optional.txt") from exc

    try:
        device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
    except Exception:
        device = "cpu"
    compute = "int8_float16" if device == "cuda" else "int8"
    print(f"[transcribe] model={model_name} device={device} compute={compute}", file=sys.stderr)
    try:
        model = WhisperModel(model_name, device=device, compute_type=compute)
    except Exception as exc:
        if device != "cuda":
            raise
        print(f"[transcribe] CUDA load failed ({exc}); falling back to CPU", file=sys.stderr)
        model = WhisperModel(model_name, device="cpu", compute_type="int8")

    audio = decode_audio_16k(video, clip_seconds)
    segments, _info = model.transcribe(audio, language=language, vad_filter=True,
                                       vad_parameters=dict(min_silence_duration_ms=250))
    out = [{"start": round(float(s.start), 2), "end": round(float(s.end), 2), "text": (s.text or "").strip()}
           for s in segments if (s.text or "").strip()]
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Transcribe a video to segment JSON")
    ap.add_argument("video")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--language", default="vi")
    ap.add_argument("--clip-seconds", type=float, default=None, help="only transcribe the first N seconds (smoke test)")
    args = ap.parse_args(argv)
    segs = transcribe(Path(args.video), Path(args.output), args.model, args.language, args.clip_seconds)
    print(f"[ok] {len(segs)} segments -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
