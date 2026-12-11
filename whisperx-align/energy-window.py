"""Print 50 ms loudness frames for a time window: python energy-window.py audio start end"""
import subprocess, sys
import numpy as np

SR = 16000
path, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", path,
                      "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
hop = int(0.05 * SR)
for i in range(0, len(a) - hop + 1, hop):
    db = 20 * np.log10(np.sqrt(np.mean(a[i:i + hop] ** 2)) + 1e-9)
    print(f"{t0 + i / SR:5.2f}s {db:6.1f} dB {'#' * max(int((db + 60) / 2), 0)}")
