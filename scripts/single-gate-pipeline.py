#!/usr/bin/env python3
"""
single-gate-pipeline.py — Quy trình Dựng Video Tối Ưu Token Tối Đa (Single-Gate Batching).
Kết hợp:
  1. detect-retakes.py: Dò câu nói lại, lặp từ, ậm ừ (Acoustic Bandpass, 20ms Crossfade, Dual-Mono, -16 LUFS).
  2. detect-face-safezone.py: Dò mặt YuNet ONNX (GPU), tính Safe-Zone TikTok/Reels/Shorts, xuất ảnh preview.

Chỉ 2 pha hoạt động:
  Pha 1 (scan): Chạy máy ngầm 100%, xuất 1 bảng tóm tắt duy nhất (~200 tokens) cho người dùng duyệt.
  Pha 2 (apply): Sau khi người dùng duyệt, thi hành render trọn gói video sạch + phụ đề chuẩn.

Cách dùng:
  # Pha 1: Quét và hiển thị bảng duyệt
  python single-gate-pipeline.py scan input/03-video-hang/video.mp4 [--platform tiktok,shorts]

  # Pha 2: Render sau khi duyệt
  python single-gate-pipeline.py apply input/03-video-hang/video.mp4 [--out-dir output/video-slug]
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def run_cmd(cmd, env=None):
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return res


def scan_pipeline(video_path: str, platform: str = "tiktok,shorts", out_dir: str = None):
    video = Path(video_path).resolve()
    if not video.is_file():
        print(f"LỖI: Không tìm thấy file {video}")
        sys.exit(1)

    stem = video.stem
    project_dir = Path(out_dir) if out_dir else Path("output") / "projects" / stem
    project_dir.mkdir(parents=True, exist_ok=True)

    scripts_dir = Path(__file__).resolve().parent
    py_exec = sys.executable

    print(f"=== BẮT ĐẦU QUÉT TỰ ĐỘNG CỤC BỘ CHO: {video.name} ===")

    # 1. Chạy dò câu lặp & ậm ừ qua detect-retakes.py
    cuts_json = project_dir / "cuts-proposal.json"
    cmd_retakes = [
        py_exec, str(scripts_dir / "detect-retakes.py"),
        str(video),
        "--fillers",
        "--output", str(cuts_json),
    ]
    res_retakes = run_cmd(cmd_retakes)
    if res_retakes.returncode != 0:
        print(f"LỖI khi dò lỗi âm thanh: {res_retakes.stderr}")
        sys.exit(1)

    # 2. Chạy dò mặt & Safe-zone qua detect-face-safezone.py
    safe_dir = project_dir / "safezone"
    cmd_face = [
        py_exec, str(scripts_dir / "detect-face-safezone.py"),
        "run", str(video),
        "--platform", platform,
        "--out-dir", str(safe_dir)
    ]
    res_face = run_cmd(cmd_face)
    if res_face.returncode != 0:
        print(f"LỖI khi dò vị trí mặt: {res_face.stderr}")
        sys.exit(1)

    # 3. Đọc kết quả cực gọn để in Báo cáo Duyệt (Single-Gate Report)
    cuts_data = []
    if cuts_json.is_file():
        try:
            with open(cuts_json, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                if isinstance(raw_data, dict) and "cuts" in raw_data:
                    cuts_data = raw_data["cuts"]
                elif isinstance(raw_data, list):
                    cuts_data = raw_data
        except Exception:
            pass

    layout_json = safe_dir / "layout.json"
    layout_data = {}
    if layout_json.is_file():
        try:
            with open(layout_json, "r", encoding="utf-8") as f:
                layout_data = json.load(f)
        except Exception:
            pass

    preview_img = safe_dir / "xem-truoc-layout.png"

    # In báo cáo cô đọng chuẩn Markdown cho Agent & User
    print("\n" + "=" * 60)
    print("📋 BÁO CÁO CHỐT DUYỆT DUY NHẤT (SINGLE-GATE REPORT)")
    print("=" * 60)

    print("\n### 1. Đề xuất các đoạn cắt (Nói vấp / Lặp câu / Âm đệm):")
    if cuts_data:
        print("| STT | Mốc cắt (giây) | Thời lượng | Đoạn văn / Lý do |")
        print("| :--- | :--- | :--- | :--- |")
        total_cut_sec = 0.0
        for i, c in enumerate(cuts_data, 1):
            dur = c.get("duration", c["end"] - c["start"])
            total_cut_sec += dur
            reason = c.get("reason", c.get("text", ""))
            print(f"| {i} | `{c['start']:.2f}s - {c['end']:.2f}s` | -{dur:.2f}s | {reason} |")
        print(f"\n*Tổng thời gian lược bỏ:* **-{total_cut_sec:.2f} giây**")
    else:
        print("-> Không phát hiện đoạn nói vấp hay câu lặp nào. Giọng nói sạch!")

    print("\n### 2. Vùng an toàn phụ đề (Safe-Zone & Né mặt):")
    align = layout_data.get("align", "duoi")
    margin_v = layout_data.get("margin_v", 320)
    font_size = layout_data.get("font_size", 42)
    face_bot = layout_data.get("face_bottom", 0.6)
    warnings = layout_data.get("warnings", [])

    print(f"- Nền tảng đích: **{', '.join(layout_data.get('platforms', ['tiktok', 'shorts']))}**")
    print(f"- Vị trí căn: **{align.upper()}**, Lề đáy `MarginV = {margin_v}px` (Vùng ngực)")
    print(f"- Đáy mặt người nói: `{face_bot*100:.1f}%` màn hình (Chữ không chạm cằm/miệng)")
    if warnings:
        for w in warnings:
            print(f"- ⚠️ Cảnh báo: {w}")

    print("\n### 3. Ảnh xem trước bố cục:")
    print(f"- File ảnh: {preview_img}")
    print("\n" + "=" * 60)
    print("👉 Hãy gõ 'Duyệt' để tự động render video, hoặc chỉ định chỉnh sửa (ví dụ: 'bỏ cắt số 1').")


def apply_pipeline(video_path: str, out_dir: str = None, cuts_file: str = None):
    video = Path(video_path).resolve()
    stem = video.stem
    project_dir = Path(out_dir) if out_dir else Path("output") / "projects" / stem
    cuts_json = Path(cuts_file) if cuts_file else project_dir / "cuts-proposal.json"
    clean_video = project_dir / f"{stem}-clean.mp4"

    scripts_dir = Path(__file__).resolve().parent
    py_exec = sys.executable

    print(f"\n=== ĐANG THI HÀNH RENDER VIDEO HOÀN CHỈNH: {clean_video.name} ===")

    cmd_apply = [
        py_exec, str(scripts_dir / "detect-retakes.py"),
        str(video),
        "--fillers",
        "--apply", str(clean_video),
        "--dual-mono",
        "--loudnorm"
    ]
    if cuts_json.is_file():
        cmd_apply.extend(["--output", str(cuts_json)])

    res = subprocess.run(cmd_apply)
    if res.returncode == 0:
        print(f"\n✅ ĐÃ XUẤT THÀNH CÔNG:")
        print(f"1. Video sạch: {clean_video}")
        clean_srt = clean_video.with_suffix(".srt")
        if clean_srt.is_file():
            print(f"2. Phụ đề khớp timeline: {clean_srt}")
    else:
        print(f"\n❌ Lỗi trong quá trình render video.")


def main():
    parser = argparse.ArgumentParser(description="Single-Gate Batching Video Pipeline (Tối ưu token)")
    subparsers = parser.add_subparsers(dest="action")

    p_scan = subparsers.add_parser("scan", help="Quét lỗi và xuất bảng duyệt")
    p_scan.add_argument("video", help="Đường dẫn file video đầu vào")
    p_scan.add_argument("--platform", default="tiktok,shorts", help="Nền tảng (tiktok,shorts,reels,youtube)")
    p_scan.add_argument("--out-dir", default=None, help="Thư mục xuất kết quả")

    p_apply = subparsers.add_parser("apply", help="Áp dụng cắt và xuất video hoàn thiện")
    p_apply.add_argument("video", help="Đường dẫn file video đầu vào")
    p_apply.add_argument("--out-dir", default=None, help="Thư mục xuất kết quả")
    p_apply.add_argument("--cuts", default=None, help="File JSON danh sách các vết cắt")

    args = parser.parse_args()
    if args.action == "scan":
        scan_pipeline(args.video, args.platform, args.out_dir)
    elif args.action == "apply":
        apply_pipeline(args.video, args.out_dir, args.cuts)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
