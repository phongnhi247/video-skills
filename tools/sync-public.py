"""Đồng bộ phần công khai từ folder làm việc riêng sang repo này, rồi kiểm tra.

Cách dùng (chạy ở thư mục gốc repo):
    python tools/sync-public.py           # chép theo manifest + kiểm tra
    python tools/sync-public.py --check   # chỉ kiểm tra, không chép

Chỉ những đường dẫn ghi trong tools/public-manifest.json mới được chép.
Các thư mục đích trong manifest bị xoá và chép lại mỗi lần chạy, nên file đã bỏ
ở nguồn cũng biến mất ở đây. Những gì không nằm trong manifest (README.md,
KAIZEN.md, tools/, overlays/, .gitignore) do repo tự quản, không bị đụng tới.
Sau khi chép, nội dung overlays/ được đè lên đúng vị trí tương ứng.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MANIFEST = REPO / "tools" / "public-manifest.json"
OVERLAYS = REPO / "overlays"
TEXT_EXT = {
    ".md", ".txt", ".json", ".py", ".mjs", ".js", ".cjs", ".ts", ".tsx", ".jsx",
    ".css", ".html", ".yml", ".yaml", ".toml", ".ps1", ".bat", ".sh", ".svg", ".csv",
}


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(f"^{out}$")


def matches(rel: str, patterns: list[str]) -> bool:
    return any(glob_to_regex(p).match(rel) for p in patterns)


def copy_tree(src: Path, dst: Path, exclude: list[str], only: list[str] | None) -> int:
    count = 0
    for f in sorted(src.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(src).as_posix()
        if only is not None and rel not in only:
            continue
        if matches(rel, exclude):
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, target)
        count += 1
    return count


def apply_replacements(paths: list[Path], rules: list[dict]) -> int:
    changed = 0
    for p in paths:
        if p.suffix.lower() not in TEXT_EXT or not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        new = text
        for r in rules:
            if "find" in r:
                new = new.replace(r["find"], r["with"])
            else:
                new = re.sub(r["regex"], r["with"].replace("$1", r"\1"), new)
        if new != text:
            p.write_text(new, encoding="utf-8", newline="")
            changed += 1
    return changed


def sync(m: dict) -> None:
    root = Path(m["source_root"])
    always = m.get("always_exclude", [])
    managed: list[Path] = []

    # Xoá các đích do manifest quản lý (đích con nằm trong đích cha được xử lý theo thứ tự).
    for entry in m["copy"]:
        dst = REPO / entry["to"]
        if dst.exists() and not any(dst.is_relative_to(x) and dst != x for x in managed):
            shutil.rmtree(dst)
        managed.append(dst)
    for dst_rel in m["files"].values():
        (REPO / dst_rel).unlink(missing_ok=True)

    for entry in m["copy"]:
        src = root / entry["from"]
        if not src.is_dir():
            sys.exit(f"Thiếu thư mục nguồn: {src}")
        n = copy_tree(src, REPO / entry["to"], entry.get("exclude", []) + always, entry.get("only"))
        print(f"  {n:5d} file  {entry['from']}  ->  {entry['to']}")

    for src_rel, dst_rel in m["files"].items():
        src, dst = root / src_rel, REPO / dst_rel
        if not src.is_file():
            sys.exit(f"Thiếu file nguồn: {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    print(f"  {len(m['files']):5d} file  lẻ ở thư mục gốc")

    if OVERLAYS.is_dir():
        n = copy_tree(OVERLAYS, REPO, [], None)
        print(f"  {n:5d} file  overlays/ đè lên")

    touched = [p for d in managed if d.exists() for p in d.rglob("*")]
    touched += [REPO / d for d in m["files"].values()]
    print(f"  {apply_replacements(touched, m.get('replace', [])):5d} file  được thay tên/đường dẫn")

    # Lệnh chạy sau khi chép (dựng lại registry, sinh .agents/skills cho Codex/Antigravity).
    for cmd in m.get("post", []):
        print(f"  $ {cmd}")
        res = subprocess.run(cmd, cwd=REPO, shell=True)
        if res.returncode != 0:
            sys.exit(f"Lệnh sau đồng bộ lỗi ({res.returncode}): {cmd}")


def check(m: dict) -> bool:
    c = m["check"]
    blocked = {e.lower() for e in c["blocked_extensions"]}
    limit = c["max_file_mb"] * 1024 * 1024
    pats = [(p["name"], re.compile(p["regex"]), p.get("skip", [])) for p in c["patterns"]]
    problems: list[str] = []
    total = 0

    for f in sorted(REPO.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(REPO).as_posix()
        if matches(rel, c["skip_paths"]):
            continue
        total += 1
        if f.suffix.lower() in blocked:
            problems.append(f"[file bị cấm]  {rel}")
        if f.stat().st_size > limit:
            problems.append(f"[file quá {c['max_file_mb']} MB]  {rel}")
        if f.suffix.lower() not in TEXT_EXT:
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for name, rx, skip in pats:
            if matches(rel, skip):
                continue
            for no, line in enumerate(lines, 1):
                hit = rx.search(line)
                if hit:
                    problems.append(f"[{name}]  {rel}:{no}  …{hit.group(0)}…")

    print(f"\nĐã soát {total} file.")
    if problems:
        print(f"PHÁT HIỆN {len(problems)} chỗ cần xử lý trước khi đẩy lên:")
        for p in problems:
            print("  " + p)
        return False
    print("Sạch: không có video, tên khách, đường dẫn máy riêng, email hay khoá API.")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="chỉ kiểm tra, không chép")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if not args.check:
        print("Đồng bộ từ", m["source_root"])
        sync(m)
    sys.exit(0 if check(m) else 1)


if __name__ == "__main__":
    main()
