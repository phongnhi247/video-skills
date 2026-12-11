#!/usr/bin/env python3
"""
Local word-level transcription using faster-whisper (CTranslate2).
100% offline after initial model download; no pickle (.pt) execution; zero telemetry.
Outputs JSON compatible with herk-edit-kit (cut-silences, cut-mistakes, validate-beat-sync, and short-form captions).
"""

import argparse
import json
import os
import site
import subprocess
import sys
from pathlib import Path
import numpy as np

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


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


def probe_duration(path: Path) -> float | None:
    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        val = float((res.stdout or "").strip())
        if val > 0:
            return round(val, 3)
    except Exception:
        pass
    return None

def decode_audio_16k(path: Path) -> np.ndarray:
    res = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0



def resolve_device_and_compute(device_arg: str, compute_arg: str | None) -> tuple[str, str]:
    import ctranslate2

    if device_arg == "auto":
        try:
            has_cuda = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            has_cuda = False
        device = "cuda" if has_cuda else "cpu"
    else:
        device = device_arg

    if compute_arg:
        compute_type = compute_arg
    else:
        compute_type = "int8_float16" if device == "cuda" else "int8"
    return device, compute_type


def main() -> None:
    register_windows_cuda_dlls()
    from faster_whisper import WhisperModel

    parser = argparse.ArgumentParser(description="Local word-level transcription via faster-whisper")
    parser.add_argument("input", help="Path to source video or audio file")
    parser.add_argument("--output", "-o", help="Output JSON path (default: <input-stem>.json)")
    parser.add_argument("--model", default="large-v3-turbo", help="Model size or HF repo (default: large-v3-turbo)")
    parser.add_argument("--language", default=None, help="ISO language code, e.g. vi or en (default: auto-detect)")
    parser.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto", help="Inference device")
    parser.add_argument("--compute-type", default=None, help="CTranslate2 compute type (default: int8_float16 on CUDA, int8 on CPU)")
    parser.add_argument("--no-vad", action="store_true", help="Disable Silero VAD filtering")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output).resolve() if args.output else input_path.with_suffix(".json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    device, compute_type = resolve_device_and_compute(args.device, args.compute_type)
    print(f"[transcribe-local] Loading model '{args.model}' on {device} ({compute_type})...", file=sys.stderr)

    try:
        model = WhisperModel(args.model, device=device, compute_type=compute_type)
    except Exception as exc:
        if device == "cuda":
            print(f"[transcribe-local] CUDA load failed ({exc}); falling back to CPU (int8)...", file=sys.stderr)
            device, compute_type = "cpu", "int8"
            model = WhisperModel(args.model, device=device, compute_type=compute_type)
        else:
            raise

    audio_16k = decode_audio_16k(input_path)
    segments_gen, info = model.transcribe(
        audio_16k,
        language=args.language,
        word_timestamps=True,
        vad_filter=not args.no_vad,
        vad_parameters=dict(min_silence_duration_ms=250),
    )

    words_out = []
    segments_out = []
    full_text_parts = []

    for seg in segments_gen:
        seg_text = (seg.text or "").strip()
        if seg_text:
            full_text_parts.append(seg_text)
        seg_words = []
        for w in seg.words or []:
            raw_word = w.word or ""
            clean_word = raw_word.strip()
            if not clean_word:
                continue
            start_t = round(float(w.start), 3)
            end_t = round(max(float(w.end), start_t + 0.01), 3)
            words_out.append(
                {
                    "text": clean_word,
                    "word": raw_word if raw_word.startswith(" ") else f" {clean_word}",
                    "start": start_t,
                    "end": end_t,
                    "type": "word",
                }
            )
            seg_words.append(
                {
                    "word": raw_word if raw_word.startswith(" ") else f" {clean_word}",
                    "text": clean_word,
                    "start": start_t,
                    "end": end_t,
                }
            )
        segments_out.append(
            {
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": seg.text,
                "words": seg_words,
            }
        )

    probed_dur = probe_duration(input_path)
    duration = probed_dur or round(float(getattr(info, "duration", 0.0) or (words_out[-1]["end"] if words_out else 0.0)), 3)

    payload = {
        "language_code": getattr(info, "language", args.language or "unknown"),
        "audio_duration_secs": duration,
        "produced_by": f"faster-whisper ({args.model}, {device}/{compute_type})",
        "text": " ".join(full_text_parts),
        "words": words_out,
        "segments": segments_out,
    }

    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[transcribe-local] ok | {len(words_out)} words | {duration:.2f}s audio | lang={payload['language_code']} | {output_path}"
    )


if __name__ == "__main__":
    main()
