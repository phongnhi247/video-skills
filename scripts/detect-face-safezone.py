#!/usr/bin/env python3
"""Phát hiện khuôn mặt bằng YuNet ONNX & Tính toán vùng an toàn cho phụ đề (Safe-zone & Face Avoidance)
Hỗ trợ 100% Windows và đa nền tảng, chạy offline bằng CPU hoặc GPU qua OpenCV / ONNX.

Cách dùng:
  # Chạy trọn gói 1 lệnh (Cắt frame -> Dò mặt -> Tính layout -> Xuất ảnh preview):
  python detect-face-safezone.py run VIDEO [--out-dir DIR] [--platform tiktok,shorts] [--style chuan|ngan]

  # Hoặc từng bước:
  python detect-face-safezone.py frames VIDEO --out-dir DIR [--samples 6]
  python detect-face-safezone.py detect DIR [--model PATH]
  python detect-face-safezone.py layout DIR [--platform tiktok|shorts|reels|youtube] [--out DIR/layout.json]
  python detect-face-safezone.py preview DIR --layout DIR/layout.json [--out DIR/preview.png]
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Preset vùng che giao diện của các nền tảng (top, bottom, left, right theo tỉ lệ 0..1)
PLATFORMS = {
    "youtube": (0.05, 0.06, 0.05, 0.05),
    "khung": (0.05, 0.05, 0.05, 0.05),
    "tiktok": (0.07, 0.25, 0.06, 0.17),
    "shorts": (0.06, 0.16, 0.05, 0.14),
    "reels": (0.14, 0.35, 0.06, 0.11),
}

WIDE_TEXT = 0.68      # Chữ rộng tối đa 68% khung hình ngang
CHAR_W = 0.5          # Bề rộng ký tự trung bình
HARD_CHAR_W = 0.45    # Trần ký tự
LINE_H = 1.2          # Chiều cao dòng
FACE_GAP = 0.02       # Khoảng cách tối thiểu giữa mặt và chữ (2% chiều cao màn hình)

DEFAULT_MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "assets", "models", "face_detection_yunet_2023mar.onnx")
# Bản gốc của OpenCV Zoo (MIT); tự tải khi thiếu và chỉ nhận đúng file này.
YUNET_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
YUNET_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"


def ensure_yunet(path):
    if os.path.isfile(path):
        return path
    import hashlib
    import urllib.request
    os.makedirs(os.path.dirname(path), exist_ok=True)
    print(f"-> Tải model YuNet từ OpenCV Zoo về {path}")
    data = urllib.request.urlopen(YUNET_URL, timeout=60).read()
    if hashlib.sha256(data).hexdigest() != YUNET_SHA256:
        raise RuntimeError("File YuNet tải về không khớp mã kiểm tra, đã bỏ.")
    with open(path, "wb") as f:
        f.write(data)
    return path


def run_cmd(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def get_video_info(video_path):
    if not os.path.isfile(video_path):
        raise FileNotFoundError(f"Không tìm thấy file: {video_path}")
    cmd = [
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height",
        "-of", "json", video_path
    ]
    res = run_cmd(cmd)
    data = json.loads(res.stdout)
    dur = float(data["format"]["duration"])
    v = next(s for s in data["streams"] if s.get("codec_type") == "video")
    return int(v["width"]), int(v["height"]), dur


# ---------------------------------------------------------------- Bước 1: Khung mẫu
def cmd_frames(video, out_dir, samples=6):
    w, h, dur = get_video_info(video)
    os.makedirs(out_dir, exist_ok=True)
    n = max(1, min(samples, 12))
    rows = [
        f"# video\t{os.path.abspath(video)}",
        f"# kich_thuoc\t{w}\t{h}",
        f"# thoi_luong\t{dur:.3f}",
        "file\tgiay"
    ]
    for k in range(n):
        t = dur * (k + 0.5) / n
        name = f"mau-{k+1:02d}.png"
        out_png = os.path.join(out_dir, name)
        res = run_cmd(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", out_png])
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg không lấy được frame tại {t:.2f}s: {res.stderr}")
        rows.append(f"{name}\t{t:.3f}")

    tsv_path = os.path.join(out_dir, "mau.tsv")
    with open(tsv_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    print(f"-> Đã trích xuất {n} khung mẫu ({w}x{h}, {dur:.1f}s) vào {out_dir}")
    return w, h, dur


# ---------------------------------------------------------------- Bước 2: Dò mặt (YuNet)
def cmd_detect(out_dir, model_path=None):
    try:
        import cv2
    except ImportError:
        raise ImportError("Cần cài đặt opencv-python-headless: pip install opencv-python-headless")

    model = model_path or ensure_yunet(DEFAULT_MODEL)
    if not os.path.isfile(model):
        raise FileNotFoundError(f"Không tìm thấy model YuNet tại: {model}")

    tsv_path = os.path.join(out_dir, "mau.tsv")
    if not os.path.isfile(tsv_path):
        raise FileNotFoundError(f"Không tìm thấy {tsv_path}. Hãy chạy lệnh 'frames' trước.")

    frame_files = []
    with open(tsv_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("file"):
                continue
            cols = line.split("\t")
            frame_files.append(cols[0])

    mat_rows = ["# file\tx\ty\tw\th\tconf"]
    faces_summary = []

    for name in frame_files:
        img_path = os.path.join(out_dir, name)
        if not os.path.isfile(img_path):
            continue
        img = cv2.imread(img_path)
        h, w, _ = img.shape

        detector = cv2.FaceDetectorYN.create(model, "", (w, h), score_threshold=0.6)
        faces = detector.detect(img)
        if faces[1] is not None and len(faces[1]) > 0:
            # Lấy mặt có độ tin cậy cao nhất
            best = max(faces[1], key=lambda x: x[-1])
            box = best[:4]
            conf = float(best[-1])
            nx, ny, nw, nh = box[0] / w, box[1] / h, box[2] / w, box[3] / h
            mat_rows.append(f"{name}\t{nx:.4f}\t{ny:.4f}\t{nw:.4f}\t{nh:.4f}\t{conf:.3f}")
            faces_summary.append((name, nx, ny, nw, nh, conf))
            print(f"  [{name}] Mặt: y={ny:.2f}..{ny+nh:.2f}, x={nx:.2f}..{nx+nw:.2f} (độ tin cậy: {conf*100:.1f}%)")
        else:
            mat_rows.append(f"{name}\tNONE")
            print(f"  [{name}] Không có khuôn mặt (NONE)")

    mat_tsv = os.path.join(out_dir, "mat.tsv")
    with open(mat_tsv, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(mat_rows) + "\n")
    print(f"-> Đã ghi toạ độ khuôn mặt vào {mat_tsv}")
    return faces_summary


# ---------------------------------------------------------------- Bước 3: Tính Layout Safe-Zone
def cmd_layout(out_dir, platforms_str="tiktok,shorts", style="chuan", size=None, position="auto", out_json=None):
    tsv_path = os.path.join(out_dir, "mau.tsv")
    mat_path = os.path.join(out_dir, "mat.tsv")
    if not os.path.isfile(tsv_path):
        raise FileNotFoundError(f"Thiếu {tsv_path}")

    # Đọc thông số video
    w, h = 1080, 1920
    with open(tsv_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("# kich_thuoc"):
                parts = line.strip().split("\t")
                w, h = int(parts[1]), int(parts[2])
                break

    horizontal = w > h
    platforms = [p.strip() for p in platforms_str.split(",") if p.strip()]
    for p in platforms:
        if p not in PLATFORMS:
            raise ValueError(f"Nền tảng không hợp lệ: {p} (Hỗ trợ: {', '.join(PLATFORMS.keys())})")

    # Safe-zone tối đa giữa các nền tảng được chọn
    top = max(PLATFORMS[p][0] for p in platforms)
    bottom = max(PLATFORMS[p][1] for p in platforms)
    left = max(PLATFORMS[p][2] for p in platforms)
    right = max(PLATFORMS[p][3] for p in platforms)

    if horizontal:
        side = (1 - WIDE_TEXT) / 2
        left, right = max(left, side), max(right, side)

    max_lines = 1 if style == "ngan" else 2
    font = size or round(h * (0.055 if horizontal else 0.045 if style == "ngan" else 0.033))
    text_w = w * (1 - left - right)
    max_chars = max(8, min(42, int(text_w / (CHAR_W * font))))
    outline = max(2, round(font * 0.07))
    block_h = max_lines * LINE_H * font + 2 * outline

    # Đọc tọa độ mặt
    face_boxes = []
    if os.path.isfile(mat_path):
        with open(mat_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                cols = line.split("\t")
                if len(cols) >= 5 and cols[1] != "NONE":
                    face_boxes.append((float(cols[1]), float(cols[2]), float(cols[3]), float(cols[4])))

    floor_y = h * (1 - bottom)
    ceil_y = h * top
    gap = h * FACE_GAP

    face_top = min((b[1] for b in face_boxes), default=None)
    face_bottom = max((b[1] + b[3] for b in face_boxes), default=None)

    fits_below = face_bottom is None or (floor_y - block_h >= face_bottom * h + gap)
    fits_above = face_top is not None and (ceil_y + block_h <= face_top * h - gap)

    warns = []
    if position == "tren" or (position == "auto" and not fits_below and fits_above):
        align = "tren"
        margin_v = round(ceil_y)
    else:
        align = "duoi"
        margin_v = round(h * bottom)

    if face_bottom is not None and align == "duoi" and not fits_below:
        warns.append("CẢNH BÁO: Phụ đề ở dưới có thể che cằm/miệng. Khuyên dùng --style ngan hoặc --position tren")
    if not face_boxes:
        warns.append("LƯU Ý: Không phát hiện thấy mặt người nói, căn theo Safe-zone chuẩn của nền tảng.")

    layout = {
        "width": w, "height": h, "orientation": "ngang" if horizontal else "doc",
        "platforms": platforms,
        "safe": {
            "top": round(ceil_y), "bottom": round(h * bottom),
            "left": round(w * left), "right": round(w * right)
        },
        "style": style, "font_size": font, "outline": outline,
        "max_chars": max_chars, "max_lines": max_lines,
        "align": align, "margin_v": margin_v,
        "margin_l": round(w * left), "margin_r": round(w * right),
        "block_h": round(block_h),
        "face_top": face_top, "face_bottom": face_bottom,
        "warnings": warns
    }

    out_file = out_json or os.path.join(out_dir, "layout.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(layout, f, indent=2, ensure_ascii=False)
    print(f"-> Bố cục phụ đề: Căn {align}, MarginV={margin_v}px, Font={font}px, Cỡ dòng={max_lines}")
    for w_msg in warns:
        print(f"  * {w_msg}")
    return layout


# ---------------------------------------------------------------- Bước 4: Ảnh xem trước (Preview)
def cmd_preview(out_dir, layout_file=None, out_png=None):
    lay_path = layout_file or os.path.join(out_dir, "layout.json")
    if not os.path.isfile(lay_path):
        raise FileNotFoundError(f"Thiếu {lay_path}. Hãy chạy lệnh 'layout' trước.")
    with open(lay_path, "r", encoding="utf-8") as f:
        lay = json.load(f)

    tsv_path = os.path.join(out_dir, "mau.tsv")
    mat_path = os.path.join(out_dir, "mat.tsv")

    frames = []
    with open(tsv_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or line.startswith("file") or not line.strip():
                continue
            cols = line.strip().split("\t")
            frames.append(cols[0])

    faces = {}
    if os.path.isfile(mat_path):
        with open(mat_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("#") or not line.strip():
                    continue
                cols = line.strip().split("\t")
                if len(cols) >= 5 and cols[1] != "NONE":
                    faces[cols[0]] = (float(cols[1]), float(cols[2]), float(cols[3]), float(cols[4]))

    w, h = lay["width"], lay["height"]
    boxes = []
    for p in lay["platforms"]:
        t, b, l, r = PLATFORMS[p]
        boxes.append(f"drawbox=x=0:y=0:w={w}:h={round(h*t)}:color=gray@0.45:t=fill")
        boxes.append(f"drawbox=x=0:y={round(h*(1-b))}:w={w}:h={round(h*b)}:color=gray@0.45:t=fill")
        if lay["orientation"] == "doc":
            boxes.append(f"drawbox=x={round(w*(1-r))}:y={round(h*0.3)}:w={round(w*r)}:h={round(h*0.5)}:color=gray@0.45:t=fill")

    sub_y = lay["margin_v"] if lay["align"] == "tren" else h - lay["margin_v"] - lay["block_h"]
    sub_box = f"drawbox=x={lay['margin_l']}:y={sub_y}:w={w - lay['margin_l'] - lay['margin_r']}:h={lay['block_h']}:color=lime@0.45:t=fill"

    tmp_dir = os.path.join(out_dir, ".preview_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    part_files = []

    try:
        for idx, fname in enumerate(frames):
            frame_path = os.path.join(out_dir, fname)
            f_box = []
            if fname in faces:
                fx, fy, fw, fh = faces[fname]
                thick = max(2, w // 240)
                f_box.append(f"drawbox=x={round(fx*w)}:y={round(fy*h)}:w={round(fw*w)}:h={round(fh*h)}:color=red@0.9:t={thick}")

            vf = ",".join(boxes + f_box + [sub_box, "scale=-2:480"])
            out_p = os.path.join(tmp_dir, f"{idx:02d}.png")
            run_cmd(["ffmpeg", "-y", "-i", frame_path, "-vf", vf, out_p])
            part_files.append(out_p)

        target_png = out_png or os.path.join(out_dir, "xem-truoc-layout.png")
        cmd = ["ffmpeg", "-y"]
        for p in part_files:
            cmd.extend(["-i", p])
        graph = f"hstack=inputs={len(part_files)}" if len(part_files) > 1 else "null"
        cmd.extend(["-filter_complex", graph, target_png])
        run_cmd(cmd)
        print(f"-> Đã tạo ảnh xem trước bố cục: {target_png}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ---------------------------------------------------------------- Run all-in-one
def cmd_run(video, out_dir=None, platforms="tiktok,shorts", style="chuan", model=None):
    base_name = os.path.splitext(os.path.basename(video))[0]
    out = out_dir or os.path.join("output", "safezone", base_name)
    print(f"=== BẮT ĐẦU QUÉT AN TOÀN PHỤ ĐỀ CHO: {os.path.basename(video)} ===")
    cmd_frames(video, out, samples=6)
    cmd_detect(out, model_path=model)
    cmd_layout(out, platforms_str=platforms, style=style)
    cmd_preview(out)
    print(f"=== HOÀN TẤT! Hãy mở xem: {os.path.join(out, 'xem-truoc-layout.png')} ===")


def main():
    parser = argparse.ArgumentParser(description="Dò mặt & Tính vùng an toàn phụ đề (Windows/Cross-platform)")
    subparsers = parser.add_subparsers(dest="cmd")

    p_run = subparsers.add_parser("run", help="Chạy trọn gói (frames + detect + layout + preview)")
    p_run.add_argument("video", help="Đường dẫn video")
    p_run.add_argument("--out-dir", default=None, help="Thư mục xuất kết quả")
    p_run.add_argument("--platform", default="tiktok,shorts", help="Nền tảng (tiktok,shorts,reels,youtube)")
    p_run.add_argument("--style", default="chuan", choices=["chuan", "ngan"], help="Style chữ 2 dòng (chuan) hoặc 1 dòng (ngan)")
    p_run.add_argument("--model", default=None, help="Đường dẫn file YuNet ONNX")

    p_frames = subparsers.add_parser("frames", help="Trích xuất khung mẫu")
    p_frames.add_argument("video", help="Đường dẫn video")
    p_frames.add_argument("--out-dir", required=True, help="Thư mục chứa khung mẫu")
    p_frames.add_argument("--samples", type=int, default=6, help="Số khung mẫu (1-12)")

    p_detect = subparsers.add_parser("detect", help="Dò mặt bằng YuNet")
    p_detect.add_argument("out_dir", help="Thư mục chứa mau.tsv")
    p_detect.add_argument("--model", default=None, help="Đường dẫn file YuNet ONNX")

    p_layout = subparsers.add_parser("layout", help="Tính layout an toàn")
    p_layout.add_argument("out_dir", help="Thư mục chứa mau.tsv và mat.tsv")
    p_layout.add_argument("--platform", default="tiktok,shorts", help="Nền tảng")
    p_layout.add_argument("--style", default="chuan", choices=["chuan", "ngan"], help="Style")

    p_preview = subparsers.add_parser("preview", help="Tạo ảnh xem trước")
    p_preview.add_argument("out_dir", help="Thư mục chứa layout.json")

    args = parser.parse_args()
    if args.cmd == "run":
        cmd_run(args.video, args.out_dir, args.platform, args.style, args.model)
    elif args.cmd == "frames":
        cmd_frames(args.video, args.out_dir, args.samples)
    elif args.cmd == "detect":
        cmd_detect(args.out_dir, args.model)
    elif args.cmd == "layout":
        cmd_layout(args.out_dir, args.platform, args.style)
    elif args.cmd == "preview":
        cmd_preview(args.out_dir)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
