#!/usr/bin/env python3
"""Re-time an existing faster-whisper transcript with whisperX forced alignment.

Safe-by-default setup:
- Only whisperx.align() is used: no whisperX ASR, no silero torch.hub code download,
  no pyannote (its telemetry is also switched off below).
- Vietnamese alignment model: dragonSwing/wav2vec2-base-vietnamese (Apache-2.0),
  fetched as safetensors only (no pickle weights), then run fully offline.

Usage:
  .venv/Scripts/python.exe align-transcript.py --download            # one-time model fetch
  .venv/Scripts/python.exe align-transcript.py audio.wav words.json  # offline alignment
Output: <transcript-stem>.aligned.json (or -o PATH) in the same schema as transcribe-local.py.
"""
import argparse
import json
import os
import sys
from pathlib import Path

os.environ["PYANNOTE_METRICS_ENABLED"] = "0"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ.setdefault("HF_HOME", str(Path(__file__).resolve().parent / "hf-cache"))

ALIGN_MODEL = "dragonSwing/wav2vec2-base-vietnamese"

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def download_model() -> None:
    from huggingface_hub import snapshot_download

    path = snapshot_download(ALIGN_MODEL, allow_patterns=["*.json", "*.safetensors", "*.txt"])
    print(f"[align] model cached (safetensors only): {path}")


def fill_missing_times(words: list[dict], seg_start: float, seg_end: float) -> int:
    """Words the model could not align (digits, symbols) get times between their neighbours."""
    missing = 0
    n = len(words)
    for i, w in enumerate(words):
        if w.get("start") is not None and w.get("end") is not None:
            continue
        missing += 1
        prev_end = next((words[j]["end"] for j in range(i - 1, -1, -1) if words[j].get("end") is not None), seg_start)
        nxt = next((j for j in range(i + 1, n) if words[j].get("start") is not None), None)
        next_start = words[nxt]["start"] if nxt is not None else seg_end
        gap_words = (nxt if nxt is not None else n) - i
        step = max((next_start - prev_end) / max(gap_words, 1), 0.02)
        w["start"] = round(prev_end, 3)
        w["end"] = round(prev_end + step, 3)
    return missing


def align(audio_path: Path, transcript_path: Path, device: str, out_path: Path | None = None) -> Path:
    os.environ["HF_HUB_OFFLINE"] = "1"
    import whisperx

    data = json.loads(transcript_path.read_text(encoding="utf-8"))
    segments = [
        {"start": float(s["start"]), "end": float(s["end"]), "text": (s.get("text") or "").strip()}
        for s in data.get("segments", [])
        if (s.get("text") or "").strip()
    ]
    if not segments:
        sys.exit("[align] transcript has no segments with text")

    audio = whisperx.load_audio(str(audio_path))
    model, meta = whisperx.load_align_model(language_code="vi", device=device, model_name=ALIGN_MODEL)
    result = whisperx.align(segments, model, meta, audio, device, return_char_alignments=False)

    words_out, segs_out, missing = [], [], 0
    for seg in result["segments"]:
        seg_words = [dict(w) for w in seg.get("words", []) if (w.get("word") or "").strip()]
        missing += fill_missing_times(seg_words, float(seg["start"]), float(seg["end"]))
        clean = []
        for w in seg_words:
            text = w["word"].strip()
            start = round(float(w["start"]), 3)
            end = round(max(float(w["end"]), start + 0.01), 3)
            item = {"text": text, "word": f" {text}", "start": start, "end": end}
            if "score" in w:
                item["score"] = round(float(w["score"]), 2)
            clean.append(item)
            words_out.append({**item, "type": "word"})
        segs_out.append({"start": round(float(seg["start"]), 3), "end": round(float(seg["end"]), 3),
                         "text": seg.get("text", ""), "words": clean})

    out = {**{k: v for k, v in data.items() if k not in ("words", "segments")},
           "produced_by": f"{data.get('produced_by', 'transcript')} + whisperx.align ({ALIGN_MODEL})",
           "words": words_out, "segments": segs_out}
    out_path = out_path or transcript_path.with_name(f"{transcript_path.stem}.aligned.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[align] ok | {len(words_out)} words | {missing} interpolated | {out_path}")
    return out_path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("audio", nargs="?", help="audio or video file the transcript was made from")
    p.add_argument("transcript", nargs="?", help="faster-whisper JSON (transcribe-local.py output)")
    p.add_argument("--download", action="store_true", help="fetch the alignment model once, then exit")
    p.add_argument("--device", default=None, help="cuda or cpu (default: cuda if available)")
    p.add_argument("--output", "-o", default=None, help="output JSON (default: <transcript-stem>.aligned.json)")
    a = p.parse_args()
    if a.download:
        download_model()
        return
    if not (a.audio and a.transcript):
        p.error("audio and transcript are required (or use --download)")
    import torch

    device = a.device or ("cuda" if torch.cuda.is_available() else "cpu")
    out = Path(a.output).resolve() if a.output else None
    align(Path(a.audio).resolve(), Path(a.transcript).resolve(), device, out)


if __name__ == "__main__":
    main()
