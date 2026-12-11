#!/usr/bin/env python3
"""
auto-cut-silence.py — Cắt khoảng lặng tự động bằng auto-editor chuẩn Talking-Head.

Quy tắc:
  - Giữ lại margin 0.2s trước và sau câu nói để không bị lẹm phụ âm đầu/cuối.
  - Ngưỡng âm thanh mặc định: 4% (-28dB).
  - Xuất ra file mp4 sạch đã gọt khoảng lặng.
"""

import argparse
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Auto cut silence using auto-editor")
    parser.add_argument("input", help="Input video file")
    parser.add_argument("output_pos", nargs="?", default=None, help="Optional positional output")
    parser.add_argument("--output", "-o", help="Output video path")
    parser.add_argument("--threshold", default="4%", help="Volume threshold (default: 4%)")
    parser.add_argument("--margin", default="0.2s", help="Margin around speech (default: 0.2s)")

    args = parser.parse_args()

    input_file = Path(args.input).resolve()
    if not input_file.exists():
        print(f"[auto-cut] Loi: Khong tim thay file {input_file}", file=sys.stderr)
        sys.exit(1)

    out_candidate = args.output or args.output_pos
    if out_candidate and out_candidate != "-o":
        output_file = Path(out_candidate).resolve()
    else:
        output_file = input_file.parent / f"{input_file.stem}_silenced.mp4"

    output_file.parent.mkdir(parents=True, exist_ok=True)

    auto_editor_bin = Path(sys.executable).parent / "auto-editor.exe"
    if not auto_editor_bin.exists():
        auto_editor_bin = "auto-editor"

    cmd = [
        str(auto_editor_bin),
        str(input_file),
        "--edit", f"audio:threshold={args.threshold}",
        "--margin", args.margin,
        "--output", str(output_file),
        "--no-open"
    ]

    print(f"[auto-cut] Dang chay auto-editor tren: {input_file.name}...")
    print(f"[auto-cut] Lenh: {' '.join(cmd)}")
    res = subprocess.run(cmd)

    if res.returncode == 0:
        print(f"[auto-cut] Thanh cong! File ket qua: {output_file}")
    else:
        print(f"[auto-cut] That bai voi ma loi: {res.returncode}", file=sys.stderr)
        sys.exit(res.returncode)


if __name__ == "__main__":
    main()
