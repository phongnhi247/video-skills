#!/usr/bin/env python3
"""
Export a herk-edit-kit project (video + word-level transcript + optional Motion Graphics / B-roll / images)
directly into a CapCut PC International draft folder (%LOCALAPPDATA%/CapCut/User Data/Projects/com.lveditor.draft/<name>).

Short-Form Retention Optimizations included automatically:
1. Dynamic Camera Movement (No Frozen Frames):
   - Splits main talking-head track on natural phrase boundaries (every ~2.0-3.8s).
   - Opening Hook (0.0s): 1.18x -> 1.0x snap-in + slow push-in.
   - Emphasis / Number / Payoff / CTA phrases: 1.15x Punch-in jump cut.
   - Narrative phrases: 1.0x -> 1.08x Slow Push-in keyframes (KFTypeScaleX / KFTypeScaleY).
2. 3-Second Muted-Viewer Hook Banner at the top of the frame (0.0s - 3.0s).
3. Open-Loop Progress Tracker Pill (e.g. "1/3 -> 2/3 -> 3/3") across the video.
4. Smart B-Roll & Image Spotlight:
   - Accepts both videos (.mp4/.webm/.mov) and images (.png/.jpg/.webp) with automatic push-in keyframes.
5. Synchronized Offline SFX Track:
   - Places sub-boom.wav (0.0s hook), soft-whoosh.wav (B-roll entry), damped-tap.wav (punch-in/numbers), and warm-tone.wav (payoff) at -12 dB.
6. Safety:
   - Refuses to overwrite if CapCut.exe is running (unless --force).
   - Automatically backs up existing draft_content.json / draft_meta_info.json to .bak.<timestamp>.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

US_PER_SEC = 1_000_000
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}

NEGATIVE_WORDS = {
    "sai", "lỗi", "mất", "tốn", "chậm", "hỏng", "rủi", "ro", "đốt", "thừa", "vấp", "kém",
    "wrong", "bad", "slow", "waste", "fail", "broken", "boring", "pointless", "mistake", "mistakes",
}
TECH_WORDS = {
    "ai", "agent", "claude", "codex", "gpu", "whisper", "capcut", "hyperframes", "code", "workflow",
    "workflows", "automation", "automations", "api", "mcp", "model", "prompt", "script",
}
PAYOFF_WORDS = {
    "nhanh", "chuẩn", "tối", "ưu", "miễn", "phí", "tự", "động", "ngay", "xong", "sạch", "mượt",
    "fast", "free", "save", "clean", "best", "want", "useful", "real", "win", "wins",
}


def uid() -> str:
    return str(uuid.uuid4()).upper()


def is_capcut_running() -> bool:
    if os.name != "nt":
        return False
    try:
        res = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq CapCut.exe", "/NH"],
            capture_output=True,
            text=True,
            check=False,
        )
        return "CapCut.exe" in (res.stdout or "")
    except Exception:
        return False


def ensure_sfx_pack(root_dir: Path) -> Path:
    sfx_dir = root_dir / "models" / "sfx"
    if not (sfx_dir / "soft-whoosh.wav").is_file():
        subprocess.run(
            ["node", str(root_dir / "scripts" / "audio-polish.mjs"), "--ensure-sfx"],
            cwd=str(root_dir),
            check=False,
            capture_output=True,
        )
    return sfx_dir


def probe_media(path: Path) -> tuple[int, int, int]:
    if path.suffix.lower() in IMAGE_EXTS:
        try:
            res = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=width,height",
                    "-of",
                    "json",
                    str(path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            info = json.loads(res.stdout)
            stream = (info.get("streams") or [{}])[0]
            return int(stream.get("width") or 1080), int(stream.get("height") or 1080), int(3.0 * US_PER_SEC)
        except Exception:
            return 1080, 1080, int(3.0 * US_PER_SEC)

    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(res.stdout)
    stream = (info.get("streams") or [{}])[0]
    w = int(stream.get("width") or 1080)
    h = int(stream.get("height") or 1920)
    dur_s = float(info.get("format", {}).get("duration") or 0.0)
    return w, h, int(round(dur_s * US_PER_SEC))


def probe_audio_duration_us(path: Path) -> int:
    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return max(40_000, int(round(float(res.stdout.strip()) * US_PER_SEC)))
    except Exception:
        return 250_000


def classify_chunk_color(words: list[str]) -> tuple[str, list[float], str, str]:
    tokens = [re.sub(r"[^\w]", "", w.lower()) for w in words]
    if any(any(ch.isdigit() for ch in t) for t in tokens):
        return "#F09025", [0.941, 0.565, 0.145], "Montserrat", "number"
    if any(t in NEGATIVE_WORDS for t in tokens):
        return "#F85149", [0.973, 0.318, 0.286], "Fraunces", "negative"
    if any(t in PAYOFF_WORDS for t in tokens):
        return "#3FB950", [0.247, 0.725, 0.314], "Fraunces", "payoff"
    if any(t in TECH_WORDS for t in tokens):
        return "#37BDF8", [0.216, 0.741, 0.973], "Montserrat", "tech"
    return "#FFFFFF", [1.0, 1.0, 1.0], "Montserrat", "neutral"


def group_words_into_chunks(words: list[dict], max_words: int = 3) -> list[dict]:
    chunks = []
    cur: list[dict] = []
    for w in words:
        text = str(w.get("text") or w.get("word") or "").strip()
        if not text:
            continue
        item = {"text": text, "start": float(w["start"]), "end": float(w["end"])}
        if cur:
            gap = item["start"] - cur[-1]["end"]
            prev_punct = cur[-1]["text"].endswith((".", ",", "!", "?", ";", ":"))
            if len(cur) >= max_words or gap > 0.28 or prev_punct:
                chunks.append(
                    {
                        "text": " ".join(x["text"] for x in cur),
                        "words": [x["text"] for x in cur],
                        "start": cur[0]["start"],
                        "end": cur[-1]["end"],
                    }
                )
                cur = []
        cur.append(item)
    if cur:
        chunks.append(
            {
                "text": " ".join(x["text"] for x in cur),
                "words": [x["text"] for x in cur],
                "start": cur[0]["start"],
                "end": cur[-1]["end"],
            }
        )
    return chunks


def make_scale_keyframes(duration_us: int, start_scale: float, end_scale: float) -> list[dict]:
    if abs(start_scale - end_scale) < 0.005:
        return []
    out = []
    for prop in ("KFTypeScaleX", "KFTypeScaleY"):
        out.append(
            {
                "id": uid(),
                "property_type": prop,
                "keyframe_list": [
                    {
                        "id": uid(),
                        "time_offset": 0,
                        "values": [start_scale],
                        "curveType": "Line",
                        "graphID": "",
                        "left_control": {"x": 0.0, "y": 0.0},
                        "right_control": {"x": 0.0, "y": 0.0},
                    },
                    {
                        "id": uid(),
                        "time_offset": max(1, duration_us - 1),
                        "values": [end_scale],
                        "curveType": "Line",
                        "graphID": "",
                        "left_control": {"x": 0.0, "y": 0.0},
                        "right_control": {"x": 0.0, "y": 0.0},
                    },
                ],
            }
        )
    return out


def build_dynamic_camera_shots(words: list[dict], total_duration_us: int) -> list[dict]:
    """
    Splits the timeline into 2.0s - 3.6s camera shots at phrase boundaries.
    Alternates between:
    - 'hook': 0.0s opening shot (1.16x -> 1.0x dynamic pull-back)
    - 'punch': 1.15x punch-in on emphasis/numbers/payoff/CTA
    - 'push': 1.0x -> 1.08x slow Ken Burns push-in
    - 'base': 1.0x clean shot
    """
    if not words or total_duration_us <= 2_500_000:
        return [{"start_us": 0, "duration_us": total_duration_us, "mode": "push", "s0": 1.0, "s1": 1.08, "y": 0.0}]

    cut_points_us = [0]
    last_cut_s = 0.0
    for i in range(1, len(words)):
        prev_end = float(words[i - 1]["end"])
        cur_start = float(words[i]["start"])
        gap = cur_start - prev_end
        prev_txt = str(words[i - 1].get("text") or words[i - 1].get("word") or "").strip()
        is_boundary = gap >= 0.18 or prev_txt.endswith((".", "!", "?", ";", ","))
        elapsed = cur_start - last_cut_s
        if (is_boundary and elapsed >= 1.8) or elapsed >= 3.4:
            cut_us = int(round(((prev_end + cur_start) / 2.0) * US_PER_SEC))
            if 400_000 < cut_us < total_duration_us - 500_000:
                cut_points_us.append(cut_us)
                last_cut_s = cur_start
    cut_points_us.append(total_duration_us)

    shots = []
    for idx in range(len(cut_points_us) - 1):
        s_us = cut_points_us[idx]
        dur_us = cut_points_us[idx + 1] - s_us
        s_sec = s_us / US_PER_SEC
        e_sec = (s_us + dur_us) / US_PER_SEC
        shot_words = [
            str(w.get("text") or w.get("word") or "").strip()
            for w in words
            if float(w["start"]) >= s_sec - 0.1 and float(w["end"]) <= e_sec + 0.1
        ]
        _, _, _, kind = classify_chunk_color(shot_words)

        if idx == 0:
            shots.append({"start_us": s_us, "duration_us": dur_us, "mode": "hook", "s0": 1.16, "s1": 1.0, "y": -0.02})
        elif idx == len(cut_points_us) - 2 or kind in ("number", "payoff", "negative"):
            prev_mode = shots[-1]["mode"]
            if prev_mode != "punch":
                shots.append({"start_us": s_us, "duration_us": dur_us, "mode": "punch", "s0": 1.15, "s1": 1.15, "y": -0.04})
            else:
                shots.append({"start_us": s_us, "duration_us": dur_us, "mode": "push", "s0": 1.0, "s1": 1.07, "y": 0.0})
        elif idx % 2 == 1:
            shots.append({"start_us": s_us, "duration_us": dur_us, "mode": "push", "s0": 1.0, "s1": 1.08, "y": 0.0})
        else:
            shots.append({"start_us": s_us, "duration_us": dur_us, "mode": "base", "s0": 1.0, "s1": 1.0, "y": 0.0})

    return shots


def make_text_material(
    material_id: str,
    text: str,
    hex_color: str,
    rgb: list[float],
    font_name: str,
    font_size: float = 13.0,
    bg_color: str = "#07121C",
    bg_alpha: float = 0.82,
    uppercase: bool = True,
) -> dict:
    display_text = text.upper() if (uppercase and font_name == "Montserrat") else text
    content_obj = {
        "text": display_text,
        "styles": [
            {
                "fill": {"content": {"solid": {"color": rgb, "alpha": 1.0}}},
                "range": [0, len(display_text)],
                "size": font_size,
                "bold": True,
                "italic": font_name == "Fraunces",
                "font": {"id": "", "path": ""},
                "strokes": [{"content": {"solid": {"color": [0.027, 0.071, 0.11], "alpha": 1.0}}, "width": 0.08}],
            }
        ],
    }
    return {
        "id": material_id,
        "type": "text",
        "add_type": 0,
        "alignment": 1,
        "background_alpha": bg_alpha,
        "background_color": bg_color,
        "background_Empower": True,
        "background_height": 0.16,
        "background_horizontal_offset": 0.0,
        "background_round_radius": 0.25,
        "background_style": 1,
        "background_vertical_offset": 0.0,
        "background_width": 0.16,
        "bold_width": 0.0,
        "border_alpha": 1.0,
        "border_color": "#07121C",
        "border_width": 0.08,
        "check_flag": 7,
        "Content": json.dumps(content_obj, ensure_ascii=False),
        "content": json.dumps(content_obj, ensure_ascii=False),
        "font_name": font_name,
        "font_size": font_size,
        "Has_shadow": True,
        "italic_degree": 10 if font_name == "Fraunces" else 0,
        "letter_spacing": 0.0,
        "line_spacing": 0.02,
        "text_color": hex_color,
        "text_size": 30,
        "typesetting": 0,
    }


def backup_if_exists(path: Path, timestamp: str) -> Path | None:
    if path.is_file():
        bak = path.with_name(f"{path.name}.bak.{timestamp}")
        shutil.copy2(path, bak)
        return bak
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Export herk-edit-kit project to CapCut PC draft with short-form retention optimizations")
    parser.add_argument("--video", required=True, help="Path to cleaned talking-head video (e.g. clean.mp4)")
    parser.add_argument("--transcript", required=True, help="Path to word-level transcript JSON")
    parser.add_argument("--name", required=True, help="CapCut draft project name")
    parser.add_argument("--hook", default=None, help="Optional 3s top Hook Banner text (default: auto from first 6 words)")
    parser.add_argument("--steps", default=None, help="Comma-separated Open-Loop steps (e.g. 'Bước 1/3,Bước 2/3,Kết quả 3/3')")
    parser.add_argument("--broll", action="append", default=[], help="Overlay video or image as <start_sec>:<path>")
    parser.add_argument("--polish-audio", action="store_true", help="Run FFmpeg voice polish (-14 LUFS + denoise + compressor) before export")
    parser.add_argument("--drafts-root", default=None, help="Override CapCut drafts directory")
    parser.add_argument("--force", action="store_true", help="Proceed even if CapCut.exe is running")
    args = parser.parse_args()

    if is_capcut_running() and not args.force:
        print(
            "Error: CapCut.exe is currently running! Close CapCut PC before running export:capcut so CapCut does not overwrite the draft.",
            file=sys.stderr,
        )
        sys.exit(1)

    root_dir = Path(__file__).resolve().parent.parent
    sfx_dir = ensure_sfx_pack(root_dir)

    video_path = Path(args.video).resolve()
    transcript_path = Path(args.transcript).resolve()
    if not video_path.is_file():
        print(f"Error: video not found: {video_path}", file=sys.stderr)
        sys.exit(1)
    if not transcript_path.is_file():
        print(f"Error: transcript not found: {transcript_path}", file=sys.stderr)
        sys.exit(1)

    if args.polish_audio:
        polished_path = video_path.with_name(f"{video_path.stem}.polished{video_path.suffix}")
        subprocess.run(
            ["node", str(root_dir / "scripts" / "audio-polish.mjs"), "--input", str(video_path), "--output", str(polished_path)],
            cwd=str(root_dir),
            check=True,
        )
        video_path = polished_path

    if args.drafts_root:
        drafts_root = Path(args.drafts_root).resolve()
    else:
        drafts_root = (
            Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
            / "CapCut"
            / "User Data"
            / "Projects"
            / "com.lveditor.draft"
        )

    safe_name = re.sub(r'[<>:"/\\|?*]', "-", args.name.strip())
    if not safe_name:
        print("Error: invalid draft name", file=sys.stderr)
        sys.exit(1)

    draft_dir = drafts_root / safe_name
    draft_dir.mkdir(parents=True, exist_ok=True)

    ts = time.strftime("%Y%m%d-%H%M%S")
    content_file = draft_dir / "draft_content.json"
    meta_file = draft_dir / "draft_meta_info.json"
    bak_c = backup_if_exists(content_file, ts)
    backup_if_exists(meta_file, ts)
    if bak_c:
        print(f"[export:capcut] Backed up existing draft to {bak_c.name}", file=sys.stderr)

    width, height, duration_us = probe_media(video_path)
    transcript = json.loads(transcript_path.read_text(encoding="utf-8"))
    words = transcript.get("words") or [
        w for seg in (transcript.get("segments") or []) for w in (seg.get("words") or [])
    ]
    chunks = group_words_into_chunks(words, max_words=3)

    main_vid_id = uid()
    video_materials = [
        {
            "id": main_vid_id,
            "type": "video",
            "path": str(video_path).replace("\\", "/"),
            "material_name": video_path.name,
            "width": width,
            "height": height,
            "duration": duration_us,
            "has_audio": True,
            "crop_ratio": "free",
        }
    ]
    speeds = []

    # 1. Dynamic Camera Track (Punch-in + Slow Push-in Keyframes)
    shots = build_dynamic_camera_shots(words, duration_us)
    video_segments = []
    sfx_events: list[tuple[int, str, float]] = [(0, "sub-boom.wav", 0.38)]

    for shot in shots:
        sp_id = uid()
        speeds.append({"id": sp_id, "type": "speed", "speed": 1.0, "mode": 0})
        kfs = make_scale_keyframes(shot["duration_us"], shot["s0"], shot["s1"])
        video_segments.append(
            {
                "id": uid(),
                "material_id": main_vid_id,
                "extra_material_refs": [sp_id],
                "source_timerange": {"start": shot["start_us"], "duration": shot["duration_us"]},
                "target_timerange": {"start": shot["start_us"], "duration": shot["duration_us"]},
                "volume": 1.0,
                "visible": True,
                "common_keyframes": kfs,
                "clip": {
                    "alpha": 1.0,
                    "flip": {"horizontal": False, "vertical": False},
                    "rotation": 0.0,
                    "scale": {"x": shot["s0"], "y": shot["s0"]},
                    "transform": {"x": 0.0, "y": shot["y"]},
                },
            }
        )
        if shot["mode"] == "punch" and shot["start_us"] > 0:
            sfx_events.append((shot["start_us"], "damped-tap.wav", 0.32))

    tracks = [{"id": uid(), "type": "video", "attribute": 0, "flag": 0, "segments": video_segments}]

    # 2. Smart B-Roll & Image Spotlight Track
    broll_segments = []
    for entry in args.broll:
        if ":" not in entry:
            continue
        start_s_str, bpath_str = entry.split(":", 1)
        bpath = Path(bpath_str).resolve()
        if not bpath.is_file():
            continue
        bw, bh, bdur_us = probe_media(bpath)
        is_img = bpath.suffix.lower() in IMAGE_EXTS
        b_id = uid()
        b_speed = uid()
        video_materials.append(
            {
                "id": b_id,
                "type": "photo" if is_img else "video",
                "path": str(bpath).replace("\\", "/"),
                "material_name": bpath.name,
                "width": bw,
                "height": bh,
                "duration": bdur_us,
                "has_audio": False,
                "crop_ratio": "free",
            }
        )
        speeds.append({"id": b_speed, "type": "speed", "speed": 1.0, "mode": 0})
        start_us = int(round(float(start_s_str) * US_PER_SEC))
        # Split-screen top spotlight for vertical videos, or centered push-in for landscape
        is_vertical = height > width
        s0 = 0.88 if is_img else 1.0
        s1 = 0.98 if is_img else 1.06
        y_pos = 0.32 if (is_vertical and is_img) else 0.0
        broll_segments.append(
            {
                "id": uid(),
                "material_id": b_id,
                "extra_material_refs": [b_speed],
                "source_timerange": {"start": 0, "duration": bdur_us},
                "target_timerange": {"start": start_us, "duration": bdur_us},
                "volume": 0.0,
                "visible": True,
                "common_keyframes": make_scale_keyframes(bdur_us, s0, s1),
                "clip": {
                    "alpha": 1.0,
                    "flip": {"horizontal": False, "vertical": False},
                    "rotation": 0.0,
                    "scale": {"x": s0, "y": s0},
                    "transform": {"x": 0.0, "y": y_pos},
                },
            }
        )
        sfx_events.append((start_us, "soft-whoosh.wav", 0.35))

    if broll_segments:
        tracks.append({"id": uid(), "type": "video", "attribute": 0, "flag": 0, "segments": broll_segments})

    # 3. Main Caption Track (Chunk Box + Keyword Color & Font Emphasis)
    text_materials = []
    text_segments = []
    for ch in chunks:
        start_us = max(0, int(round(ch["start"] * US_PER_SEC)))
        end_us = max(start_us + 80_000, int(round(ch["end"] * US_PER_SEC)))
        dur_chunk_us = end_us - start_us
        hex_color, rgb, font_name, kind = classify_chunk_color(ch["words"])
        tid = uid()
        text_materials.append(
            make_text_material(
                tid,
                ch["text"],
                hex_color,
                rgb,
                font_name,
                font_size=14.5 if font_name == "Fraunces" else 13.0,
            )
        )
        text_segments.append(
            {
                "id": uid(),
                "material_id": tid,
                "source_timerange": {"start": 0, "duration": dur_chunk_us},
                "target_timerange": {"start": start_us, "duration": dur_chunk_us},
                "visible": True,
                "clip": {
                    "alpha": 1.0,
                    "flip": {"horizontal": False, "vertical": False},
                    "rotation": 0.0,
                    "scale": {"x": 1.06 if font_name == "Fraunces" else 1.0, "y": 1.06 if font_name == "Fraunces" else 1.0},
                    "transform": {"x": 0.0, "y": -0.42},
                },
            }
        )
        if kind == "payoff":
            sfx_events.append((start_us, "warm-tone.wav", 0.28))

    if text_segments:
        tracks.append({"id": uid(), "type": "text", "attribute": 0, "flag": 0, "segments": text_segments})

    # 4. Overlay Text Track: 3-Second Muted Hook Banner + Open-Loop Progress Pill
    overlay_text_segments = []
    hook_text = args.hook
    if not hook_text and words:
        hook_words = [str(w.get("text") or w.get("word") or "").strip() for w in words[:6]]
        hook_text = " ".join(w for w in hook_words if w)
    if hook_text:
        hook_dur_us = min(duration_us, int(2.8 * US_PER_SEC))
        hook_id = uid()
        text_materials.append(
            make_text_material(
                hook_id,
                f"⚡ {hook_text}",
                "#37BDF8",
                [0.216, 0.741, 0.973],
                "Plus Jakarta Sans",
                font_size=11.0,
                bg_color="#0D2031",
                bg_alpha=0.92,
                uppercase=True,
            )
        )
        overlay_text_segments.append(
            {
                "id": uid(),
                "material_id": hook_id,
                "source_timerange": {"start": 0, "duration": hook_dur_us},
                "target_timerange": {"start": 0, "duration": hook_dur_us},
                "visible": True,
                "clip": {
                    "alpha": 1.0,
                    "flip": {"horizontal": False, "vertical": False},
                    "rotation": 0.0,
                    "scale": {"x": 1.0, "y": 1.0},
                    "transform": {"x": 0.0, "y": 0.68},
                },
            }
        )

    steps_list = [s.strip() for s in (args.steps.split(",") if args.steps else ["Bước 1/3", "Bước 2/3", "Kết quả 3/3"]) if s.strip()]
    if steps_list and duration_us >= 4_500_000:
        avail_start = min(int(3.0 * US_PER_SEC), duration_us // 4)
        span_us = max(1_000_000, (duration_us - avail_start) // len(steps_list))
        for i, label in enumerate(steps_list):
            st_us = avail_start + i * span_us
            d_us = span_us if i < len(steps_list) - 1 else (duration_us - st_us)
            if d_us <= 0:
                continue
            pid = uid()
            text_materials.append(
                make_text_material(
                    pid,
                    f"▸ {label}",
                    "#F09025" if i == len(steps_list) - 1 else "#FFFFFF",
                    [0.941, 0.565, 0.145] if i == len(steps_list) - 1 else [1.0, 1.0, 1.0],
                    "Plus Jakarta Sans",
                    font_size=9.5,
                    bg_color="#07121C",
                    bg_alpha=0.75,
                    uppercase=False,
                )
            )
            overlay_text_segments.append(
                {
                    "id": uid(),
                    "material_id": pid,
                    "source_timerange": {"start": 0, "duration": d_us},
                    "target_timerange": {"start": st_us, "duration": d_us},
                    "visible": True,
                    "clip": {
                        "alpha": 1.0,
                        "flip": {"horizontal": False, "vertical": False},
                        "rotation": 0.0,
                        "scale": {"x": 1.0, "y": 1.0},
                        "transform": {"x": 0.0, "y": 0.78},
                    },
                }
            )
            sfx_events.append((st_us, "dry-click.wav", 0.25))

    if overlay_text_segments:
        tracks.append({"id": uid(), "type": "text", "attribute": 0, "flag": 0, "segments": overlay_text_segments})

    # 5. Synchronized Offline SFX Audio Track (Deduplicated so cues never stack closer than 0.35s)
    sfx_events.sort(key=lambda x: x[0])
    audio_materials = []
    audio_segments = []
    last_sfx_us = -1_000_000
    for cue_us, wav_name, vol in sfx_events:
        if cue_us - last_sfx_us < 350_000:
            continue
        wav_path = sfx_dir / wav_name
        if not wav_path.is_file():
            continue
        adur_us = min(probe_audio_duration_us(wav_path), max(40_000, duration_us - cue_us))
        if adur_us <= 0:
            continue
        aid = uid()
        asp_id = uid()
        audio_materials.append(
            {
                "id": aid,
                "type": "extract_music",
                "path": str(wav_path).replace("\\", "/"),
                "name": wav_name,
                "duration": adur_us,
            }
        )
        speeds.append({"id": asp_id, "type": "speed", "speed": 1.0, "mode": 0})
        audio_segments.append(
            {
                "id": uid(),
                "material_id": aid,
                "extra_material_refs": [asp_id],
                "source_timerange": {"start": 0, "duration": adur_us},
                "target_timerange": {"start": cue_us, "duration": adur_us},
                "volume": vol,
                "visible": True,
            }
        )
        last_sfx_us = cue_us

    if audio_segments:
        tracks.append({"id": uid(), "type": "audio", "attribute": 0, "flag": 0, "segments": audio_segments})

    now_us = int(time.time() * US_PER_SEC)
    draft_content = {
        "id": uid(),
        "version": 360000,
        "new_version": "110.0.0",
        "name": safe_name,
        "duration": duration_us,
        "fps": 30.0,
        "create_time": now_us,
        "update_time": now_us,
        "canvas_config": {
            "width": width,
            "height": height,
            "ratio": "9:16" if height > width else "16:9",
        },
        "materials": {
            "videos": video_materials,
            "texts": text_materials,
            "speeds": speeds,
            "audios": audio_materials,
            "canvases": [],
            "effects": [],
            "stickers": [],
            "transitions": [],
            "video_effects": [],
        },
        "tracks": tracks,
    }

    draft_meta = {
        "draft_id": draft_content["id"],
        "draft_name": safe_name,
        "draft_fold_path": str(draft_dir).replace("\\", "/"),
        "draft_root_path": str(drafts_root).replace("\\", "/"),
        "tm_draft_create": now_us,
        "tm_draft_modified": now_us,
        "tm_duration": duration_us,
    }

    content_file.write_text(json.dumps(draft_content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    meta_file.write_text(json.dumps(draft_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "ok": True,
                "draftName": safe_name,
                "draftDir": str(draft_dir),
                "durationSecs": round(duration_us / US_PER_SEC, 2),
                "cameraShots": len(shots),
                "captionChunks": len(text_segments),
                "hookAndProgressOverlays": len(overlay_text_segments),
                "brollClips": len(broll_segments),
                "sfxCues": len(audio_segments),
                "backupCreated": bool(bak_c),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
