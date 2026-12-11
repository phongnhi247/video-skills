# Cài môi trường whisperX riêng, chỉ dùng phần căn thời gian từng chữ (alignment).
# Phiên bản đã khoá; có card NVIDIA thì cài torch CUDA 12.8, không có thì cài bản CPU.
# Cần: uv (https://docs.astral.sh/uv/). Chạy: powershell -ExecutionPolicy Bypass -File install.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "Chưa có uv. Cài bằng: winget install --id=astral-sh.uv -e"
}

uv venv --python 3.12 .venv -q
$py = ".venv\Scripts\python.exe"

$hasNvidia = [bool](Get-Command nvidia-smi -ErrorAction SilentlyContinue)
$index = if ($hasNvidia) { "https://download.pytorch.org/whl/cu128" } else { "https://download.pytorch.org/whl/cpu" }
Write-Host "Cài torch từ $index"
uv pip install --python $py "torch==2.8.*" "torchaudio==2.8.*" "torchvision==0.23.*" --index-url $index
uv pip install --python $py "whisperx==3.8.6"

# Tải mô hình căn thời gian tiếng Việt (Apache-2.0, chỉ file safetensors/json/txt).
& $py align-transcript.py --download
& $py -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
