#!/usr/bin/env python3
"""
Quạ HD Sound Effects Library Helper (models/sfx/qua-hd/).
Provides instant lookup, category presets, waveform peak detection, and on-demand Google Drive download
for all 2,376 sound effects in BASIC SFX QUẠ HD (497 core files pre-cached offline).

Usage:
  python scripts/qua-sfx.py stats
  python scripts/qua-sfx.py presets
  python scripts/qua-sfx.py search "check"
  python scripts/qua-sfx.py peak "QUẠ BASIC/anvil-high-pitched-ting-SBA-300283977.mp3"
"""

import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
SFX_ROOT = ROOT_DIR / "models" / "sfx" / "qua-hd"
MANIFEST_PATH = SFX_ROOT / "manifest.json"

# 6 SFX mẫu kinh điển trong video Quạ HD + các nhóm thực chiến
PRESETS = {
    "hook_high_pitch": [
        "QUẠ BASIC/anvil-high-pitched-ting-SBA-300283977.mp3",
        "QUẠ BASIC/shine ding.mp3",
        "QUẠ BASIC/chime-shimmer-SBA-300148303.mp3",
        "SFX NHẬT BẢN/タイトル表示.mp3",
        "SFX NHẬT BẢN/ニュースタイトル表示1.mp3",
    ],
    "check_confirm": [
        "QUẠ BASIC/Check 2.wav",
        "QUẠ BASIC/Check 4.mp3",
        "QUẠ BASIC/Check 3.mp3",
        "QUẠ BASIC/Check 5.mp3",
        "SFX NHẬT BẢN/決定ボタンを押す3.mp3",
    ],
    "magic_click": [
        "QUẠ BASIC/Magic click sfx.mp3",
        "QUẠ BASIC/click-match-SBA-300139673.mp3",
        "QUẠ BASIC/Button Click2.wav",
        "QUẠ BASIC/Click_07.wav",
        "QUẠ BASIC/Finger snap sound effect.mp3",
    ],
    "motion_whoosh": [
        "QUẠ BASIC/ES_Motion, Graphic, Slide, Whoosh - Epidemic Sound.wav",
        "QUẠ BASIC/ES_Swipe 08 - Epidemic Sound.wav",
        "QUẠ BASIC/ES_Whoosh 02 - Epidemic Sound.wav",
        "QUẠ BASIC/reveal-transition-sound-effect-SBA-300421284.mp3",
    ],
    "tech_transform": [
        "QUẠ BASIC/fast-hi-tech-transformation-SBA-300462122.mp3",
        "QUẠ BASIC/fast-rise-SBA-300287059.mp3",
        "QUẠ BASIC/Beep Transition.wav",
        "QUẠ BASIC/Glitch - 1.wav",
    ],
    "soft_pop_alternation": [
        "QUẠ BASIC/cartoon-pop-up-SBA-300462910.mp3",
        "QUẠ BASIC/pop-plop-alert-2-user-interface-notification-SBA-300463304.mp3",
        "QUẠ BASIC/Cute Appearance Sound Effect.mp3",
        "Anime SFX/Surprise Pop.mp3",
        "Anime SFX/Dream Bubble.mp3",
    ],
    "impact_sub_drop": [
        "QUẠ BASIC/cinematic-whoosh-to-sub-drop-6-SBA-300426173.mp3",
        "QUẠ BASIC/ES_Impact, Dark, Cinematic, Snappy Hit - Epidemic Sound.wav",
        "QUẠ BASIC/Approach & Bass Drop 02.wav",
        "SUSPEND ALERT/HitBoomImpactThud (Movie Trailer Cinematic) - Sound Effect.mp3",
    ],
    "warning_mistake": [
        "SUSPEND ALERT/erro.mp3",
        "SUSPEND ALERT/MGS ALERT.mp3",
        "QUẠ BASIC/WINDOWS XP Error sound.mp3",
        "Anime SFX/Awkward Pause.mp3",
    ],
}


def load_manifest() -> list[dict]:
    if not MANIFEST_PATH.is_file():
        return []
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def find_peak_offset_sec(audio_path: Path) -> float:
    """Find the timestamp (seconds) of the highest amplitude transient peak using ffmpeg."""
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(audio_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "s16le",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, check=False)
    pcm = res.stdout
    if not pcm or len(pcm) < 2:
        return 0.0
    import array

    samples = array.array("h")
    samples.frombytes(pcm[: len(pcm) - (len(pcm) % 2)])
    if not samples:
        return 0.0
    max_idx = max(range(len(samples)), key=lambda i: abs(samples[i]))
    return round(max_idx / 16000.0, 4)


def main() -> None:
    parser = argparse.ArgumentParser(description="Quạ HD SFX Library CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("stats", help="Show local & manifest statistics")
    sub.add_parser("presets", help="Show curated Quạ HD preset files and their peak offsets")

    p_search = sub.add_parser("search", help="Search SFX by keyword")
    p_search.add_argument("query", help="Keyword to search")

    p_peak = sub.add_parser("peak", help="Find transient waveform peak timestamp (seconds)")
    p_peak.add_argument("rel_path", help="Relative path under models/sfx/qua-hd/")

    args = parser.parse_args()
    manifest = load_manifest()

    if args.cmd == "stats":
        local_files = [
            p for p in SFX_ROOT.rglob("*") if p.is_file() and p.name != "manifest.json"
        ]
        print(f"Kho SFX Quạ HD: {SFX_ROOT}")
        print(f"  - Tổng mục trong manifest.json : {len(manifest)} files")
        print(f"  - Đã tải sẵn offline trên máy  : {len(local_files)} files")
        by_folder = {}
        for p in local_files:
            top = p.relative_to(SFX_ROOT).parts[0]
            by_folder[top] = by_folder.get(top, 0) + 1
        for k, v in sorted(by_folder.items()):
            print(f"    + {k}: {v} files")

    elif args.cmd == "presets":
        for group, rel_list in PRESETS.items():
            print(f"\n[{group}]")
            for rel in rel_list:
                p = SFX_ROOT / rel
                exists = p.is_file()
                peak = find_peak_offset_sec(p) if exists else -1.0
                print(f"  - {'[OK]' if exists else '[MISSING]'} {rel} (peak @ {peak:.3f}s)")

    elif args.cmd == "search":
        q = args.query.lower()
        hits = [m for m in manifest if q in m["path"].lower()]
        print(f"Tìm thấy {len(hits)} kết quả cho '{args.query}':")
        for m in hits[:30]:
            local = (SFX_ROOT / m["path"]).is_file()
            print(f"  {'[LOCAL]' if local else '[CLOUD]'} {m['path']} ({m['size']//1024} KB)")

    elif args.cmd == "peak":
        p = SFX_ROOT / args.rel_path
        if not p.is_file():
            print(f"Không tìm thấy file: {p}", file=sys.stderr)
            sys.exit(1)
        peak = find_peak_offset_sec(p)
        print(json.dumps({"path": str(p), "peak_sec": peak}, ensure_ascii=False))


if __name__ == "__main__":
    main()
