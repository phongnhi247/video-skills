# Cài bộ lõi dựng video một lần (Windows). Chạy ở thư mục gốc bộ lõi:
#   powershell -ExecutionPolicy Bypass -File scripts/cai-dat.ps1
# Cần sẵn: git, Node.js 20+, ffmpeg, uv. Thiếu cái nào thì lệnh báo cách cài bằng winget.
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

# Windows giới hạn đường dẫn 260 ký tự; thư viện transformers có file nằm rất sâu trong .venv.
$longPaths = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -ErrorAction SilentlyContinue).LongPathsEnabled
if ($root.Length -gt 60 -and $longPaths -ne 1) {
    Write-Error "Thư mục '$root' quá sâu ($($root.Length) ký tự). Chép repo ra đường dẫn ngắn (ví dụ D:\video\video-skills) rồi chạy lại."
}

$need = @{
    "git"    = "winget install --id Git.Git -e"
    "node"   = "winget install --id OpenJS.NodeJS.LTS -e"
    "ffmpeg" = "winget install --id Gyan.FFmpeg -e"
    "uv"     = "winget install --id astral-sh.uv -e"
}
$missing = $need.Keys | Where-Object { -not (Get-Command $_ -ErrorAction SilentlyContinue) }
if ($missing) {
    $missing | ForEach-Object { Write-Host "Thiếu $_ -> $($need[$_])" }
    Write-Error "Cài các công cụ trên, mở lại cửa sổ dòng lệnh rồi chạy lại."
}

Write-Host "1/4 Gói Node (HyperFrames, xuất CapCut)"
npm ci --no-audit --no-fund

Write-Host "2/4 Môi trường Python .venv (faster-whisper, quét mặt, tách nền)"
uv venv --python 3.12 .venv -q
$py = ".venv\Scripts\python.exe"
uv pip install --python $py -r requirements-core.txt
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    Write-Host "   Có card NVIDIA: cài thư viện CUDA 12 cho faster-whisper"
    uv pip install --python $py "nvidia-cublas-cu12==12.9.2.10" "nvidia-cudnn-cu12==9.27.0.42"
} else {
    Write-Host "   Không thấy card NVIDIA: faster-whisper sẽ chạy bằng CPU (chậm hơn)"
}

Write-Host "3/4 whisperX chỉ-căn-thời-gian (môi trường riêng)"
$align = @("whisperx-align", "..\tools\whisperx") | Where-Object { Test-Path (Join-Path $_ "install.ps1") } | Select-Object -First 1
if ($align) {
    & powershell -ExecutionPolicy Bypass -File (Join-Path $align "install.ps1")
} else {
    Write-Warning "Không thấy thư mục whisperx-align; transcript sẽ dùng thời gian của faster-whisper (--no-align)."
}

Write-Host "4/4 Đồng bộ skill sang .agents/skills (Codex, Antigravity)"
npm run sync:skills

Write-Host "Xong. Kiểm tra nhanh: node scripts/setup.mjs"
