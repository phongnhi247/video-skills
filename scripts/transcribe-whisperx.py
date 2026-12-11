#!/usr/bin/env python3
"""
Word-level Vietnamese transcript with forced-aligned timestamps (safe local pipeline).

1. faster-whisper (scripts/transcribe-local.py, this venv) writes the transcript.
2. whisperX forced alignment (folder whisperx-align/ beside scripts/, or ../tools/whisperx,
   each with its own venv) re-times every word against the audio, fully offline.

Security choices (reviewed 2026-12-11): no whisperX ASR, no silero torch.hub download,
no pyannote telemetry; alignment model dragonSwing/wav2vec2-base-vietnamese
(Apache-2.0, safetensors only). Same CLI and output schema as before, so
master-pipeline.py and detect-retakes.py (<stem>.whisperx.json) keep working.
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPTS = Path(__file__).resolve().parent
ALIGN_CANDIDATES = [SCRIPTS.parent / "whisperx-align", SCRIPTS.parents[1] / "tools" / "whisperx"]
ALIGN_DIR = next((d for d in ALIGN_CANDIDATES if (d / "align-transcript.py").is_file()), ALIGN_CANDIDATES[0])
ALIGN_PY = ALIGN_DIR / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
ALIGN_SCRIPT = ALIGN_DIR / "align-transcript.py"


def run(cmd: list[str]) -> None:
    print("[whisperx] $ " + " ".join(cmd), file=sys.stderr)
    subprocess.run(cmd, check=True)


def main() -> None:
    p = argparse.ArgumentParser(description="faster-whisper transcript + offline whisperX forced alignment")
    p.add_argument("input", help="Path to input audio/video file")
    p.add_argument("--output", "-o", help="Output JSON path (default: <input-stem>.whisperx.json)")
    p.add_argument("--model", default="large-v3-turbo", help="faster-whisper model (default: large-v3-turbo)")
    p.add_argument("--language", "-l", default="vi", help="Language code (default: vi)")
    p.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto")
    p.add_argument("--compute-type", default=None, help="CTranslate2 compute type for faster-whisper")
    p.add_argument("--batch-size", type=int, default=None, help="Ignored; kept for old callers")
    p.add_argument("--no-align", action="store_true", help="Keep faster-whisper timestamps only")
    a = p.parse_args()

    src = Path(a.input).resolve()
    if not src.is_file():
        sys.exit(f"[whisperx] Lỗi: Không tìm thấy file {src}")
    out = Path(a.output).resolve() if a.output else src.with_name(f"{src.stem}.whisperx.json")
    out.parent.mkdir(parents=True, exist_ok=True)

    if a.language != "vi" and not a.no_align:
        print("[whisperx] Mô hình căn chỉnh chỉ cài cho tiếng Việt; giữ timestamp faster-whisper.", file=sys.stderr)
        a.no_align = True
    if not a.no_align and not (ALIGN_PY.is_file() and ALIGN_SCRIPT.is_file()):
        sys.exit(f"[whisperx] Thiếu môi trường căn chỉnh tại {ALIGN_DIR} (chạy install.ps1 hoặc install.sh trong thư mục đó)")

    with tempfile.TemporaryDirectory() as tmp:
        raw = out if a.no_align else Path(tmp) / f"{src.stem}.raw.json"
        cmd = [sys.executable, str(SCRIPTS / "transcribe-local.py"), str(src), "-o", str(raw),
               "--model", a.model, "--language", a.language, "--device", a.device]
        if a.compute_type:
            cmd += ["--compute-type", a.compute_type]
        run(cmd)
        if not a.no_align:
            run([str(ALIGN_PY), str(ALIGN_SCRIPT), str(src), str(raw), "-o", str(out)])

    print(f"[whisperx] HOÀN TẤT: {out}")


if __name__ == "__main__":
    main()
