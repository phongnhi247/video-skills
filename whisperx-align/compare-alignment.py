"""Compare two word-timed transcripts against the audio.

Metric: loudness (RMS, 50 ms window) right at each word start and end. A good cut point
between words sits in quiet audio, so lower boundary loudness means cleaner cut points.
Usage: python compare-alignment.py audio original.json aligned.json
"""
import json, subprocess, sys
import numpy as np

SR = 16000


def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def rms_db(audio, t, win=0.05):
    a = int(max(t - win / 2, 0) * SR)
    seg = audio[a:a + int(win * SR)]
    return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9) if len(seg) else -120


def words(path):
    return json.load(open(path, encoding="utf-8"))["words"]


audio = load_audio(sys.argv[1])
orig, new = words(sys.argv[2]), words(sys.argv[3])
print(f"words: original {len(orig)} | aligned {len(new)}")
for name, ws in (("faster-whisper", orig), ("whisperX align", new)):
    starts = np.array([rms_db(audio, w["start"]) for w in ws])
    ends = np.array([rms_db(audio, w["end"]) for w in ws])
    gaps = [b["start"] - a["end"] for a, b in zip(ws, ws[1:])]
    print(f"{name:<15} start loudness median {np.median(starts):6.1f} dB | end loudness median {np.median(ends):6.1f} dB"
          f" | gaps >=0.15s: {sum(g >= 0.15 for g in gaps)} | overlaps: {sum(g < 0 for g in gaps)}")
if len(orig) == len(new):
    d = np.array([abs(a["start"] - b["start"]) for a, b in zip(orig, new)])
    print(f"start shift: median {np.median(d)*1000:.0f} ms, p90 {np.percentile(d, 90)*1000:.0f} ms, max {d.max()*1000:.0f} ms")
