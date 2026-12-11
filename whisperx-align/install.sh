#!/usr/bin/env bash
# Isolated whisperX install (alignment only). Pinned versions.
# NVIDIA GPU -> torch CUDA 12.8; otherwise CPU torch. Needs uv (https://docs.astral.sh/uv/).
set -euo pipefail
cd "$(dirname "$0")"
uv venv --python 3.12 .venv -q
if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe; else PY=.venv/bin/python; fi
if command -v nvidia-smi >/dev/null 2>&1; then
  INDEX=https://download.pytorch.org/whl/cu128
else
  INDEX=https://download.pytorch.org/whl/cpu
fi
uv pip install --python "$PY" "torch==2.8.*" "torchaudio==2.8.*" "torchvision==0.23.*" --index-url "$INDEX"
uv pip install --python "$PY" "whisperx==3.8.6"
"$PY" align-transcript.py --download
"$PY" -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
