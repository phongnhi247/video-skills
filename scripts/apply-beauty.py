#!/usr/bin/env python3
"""
apply-beauty.py — Giai đoạn 2 (Custom): Bộ lọc làm đẹp & làm mịn da chuẩn CapCut Pro.

Đặc điểm kỹ thuật:
  - Smart Edge-Preserving Surface Smoothing: Chỉ làm mịn phẳng vùng da, ngắt bộ lọc tại mắt, chân mày, môi, tóc.
  - Contrast Adaptive Sharpening (CAS): Tăng độ trong, sắc nét đôi mắt và chi tiết khuôn mặt.
  - Midtone Gamma Brightening: Nâng sáng da tự nhiên không gây bóng dầu hay bệt sáng.

Sử dụng:
  python herk-edit-kit/scripts/apply-beauty.py <input-video> [-o output-video] [--mode capcut|studio|frequency]
"""

import argparse
import subprocess
import sys
from pathlib import Path

# Fix Windows console UTF-8
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Giai đoạn 2 Custom: Làm mịn da & sáng da chuẩn CapCut Pro")
    parser.add_argument("input", help="Đường dẫn file video đầu vào")
    parser.add_argument("--output", "-o", help="Đường dẫn file video xuất ra")
    parser.add_argument(
        "--mode",
        choices=["capcut", "studio", "frequency"],
        default="capcut",
        help="Chế độ làm đẹp (mặc định: capcut - Smart Surface + CAS Sharpening)",
    )
    parser.add_argument(
        "--smooth-strength",
        type=float,
        default=0.6,
        help="Độ mịn da (dải 0.2 - 1.0, mặc định: 0.6)",
    )
    parser.add_argument(
        "--sharp-strength",
        type=float,
        default=0.45,
        help="Độ sắc nét mắt & tóc CAS (dải 0.1 - 0.8, mặc định: 0.45)",
    )

    args = parser.parse_args()
    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"[apply-beauty] Lỗi: Không tìm thấy file {input_path}", file=sys.stderr)
        sys.exit(1)

    if args.output:
        output_path = Path(args.output).resolve()
    else:
        output_path = input_path.parent / f"{input_path.stem}_beauty.mp4"

    # Xây dựng filtergraph theo chế độ
    if args.mode == "capcut":
        # Smart Surface + CAS Sharpening + Midtone Gamma (Chuẩn CapCut Pro)
        ls_val = -round(abs(args.smooth_strength), 2)
        cas_val = round(args.sharp_strength, 2)
        vf_filters = [
            f"smartblur=lr=2.2:ls={ls_val}:lt=-6",
            f"cas={cas_val}",
            "eq=gamma=1.04:contrast=1.02:saturation=1.02",
        ]
    elif args.mode == "frequency":
        # Tách tần số giữ lỗ chân lông tự nhiên
        vf_filters = [
            "smartblur=lr=1.8:ls=-0.45:lt=-5",
            "unsharp=5:5:0.8:3:3:0.0",
            "eq=gamma=1.03:contrast=1.02:saturation=1.02",
        ]
    else:  # studio
        # Studio Clean Clarity (không làm mờ, chỉ tăng độ trong và sáng khối)
        vf_filters = [
            "cas=0.5",
            "eq=gamma=1.05:contrast=1.03:saturation=1.03",
        ]

    vf_str = ",".join(vf_filters)

    print("\n" + "=" * 70)
    print("  ✨ GIAI ĐOẠN 2 (CUSTOM): BỘ LỌC LÀM ĐẸP DA CAPCUT PRO")
    print(f"  * File vào: {input_path.name}")
    print(f"  * File ra : {output_path.name}")
    print(f"  * Chế độ  : {args.mode.upper()}")
    print(f"  * Filter  : {vf_str}")
    print("=" * 70)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-vf",
        vf_str,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        str(output_path),
    ]
    subprocess.run(cmd, check=True)
    print(f"\n>> Đã xuất video làm đẹp hoàn tất: {output_path}\n")


if __name__ == "__main__":
    main()
