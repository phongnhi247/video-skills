#!/usr/bin/env python3
"""Shared helpers for the Ironman whiteboard video pipeline (profile/project loading,
ffprobe wrappers, SRT parsing, ASS subtitle builder, layout checks)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = Path(os.environ.get("IRONMAN_WORKSPACE", str(SKILL_ROOT.parent))).resolve()
PROFILES_DIR = SKILL_ROOT / "profiles"
PROJECTS_DIR = SKILL_ROOT / "projects"
FORMATS = ("16x9", "9x16")


class PipelineError(RuntimeError):
    """Raised for user-fixable pipeline problems (missing files, invalid project)."""


# ──────────────────────────────────────────────────────────────
# Paths, profile, project
# ──────────────────────────────────────────────────────────────
def workspace_path(value: str | Path) -> Path:
    """Resolve a path stored in project.json: absolute stays, relative is under the workspace root."""
    p = Path(value)
    return p if p.is_absolute() else WORKSPACE_ROOT / p


def load_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PipelineError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise PipelineError(f"Invalid JSON in {path}: {exc}") from exc


def load_profile(name: str) -> dict[str, Any]:
    return load_json(PROFILES_DIR / f"{name}.json")


@dataclass
class Chapter:
    id: str
    start: float
    end: float
    title_vi: str = ""
    kind: str = "slide"  # "slide" | "chapter_card"
    kicker: str = ""
    headline: str = ""
    source_start: float | None = None
    source_end: float | None = None

    @property
    def duration(self) -> float:
        return self.end - self.start

    @property
    def mid(self) -> float:
        return 0.5 * (self.start + self.end)

    @property
    def source_mid(self) -> float:
        if self.source_start is not None and self.source_end is not None:
            return 0.5 * (self.source_start + self.source_end)
        return self.mid


@dataclass
class Project:
    dir: Path
    data: dict[str, Any]
    profile: dict[str, Any]
    output_dir: Path
    chapters: list[Chapter] = field(default_factory=list)

    @property
    def slug(self) -> str:
        return self.data["slug"]

    @property
    def output_name(self) -> str:
        return self.data["output_name"]

    @property
    def source_video(self) -> Path:
        return workspace_path(self.data["source_video"])

    @property
    def srt_path(self) -> Path:
        return self.dir / self.data["subtitles"]

    def slides_dir(self, fmt: str) -> Path:
        return self.dir / f"slides_{fmt}"

    def scenes_dir(self, fmt: str) -> Path:
        return self.output_dir / f"scenes_{fmt}"

    def renders_dir(self, fmt: str) -> Path:
        return self.output_dir / f"renders_{fmt}"

    def no_bgm_mp4(self, fmt: str) -> Path:
        return self.output_dir / f"{self.output_name}-{fmt}-no-bgm.mp4"

    def final_mp4(self, fmt: str) -> Path:
        return self.output_dir / f"{self.output_name}-{fmt}.mp4"

    def fmt_cfg(self, fmt: str) -> dict[str, Any]:
        if fmt not in self.profile["formats"]:
            raise PipelineError(f"Unknown format '{fmt}'. Use one of: {', '.join(self.profile['formats'])}")
        return self.profile["formats"][fmt]


def resolve_project_dir(arg: str | Path) -> Path:
    candidate = Path(arg)
    options = [candidate, SKILL_ROOT / candidate, PROJECTS_DIR / str(arg)]
    for opt in options:
        if (opt / "project.json").is_file():
            return opt.resolve()
    raise PipelineError(f"Project not found (no project.json): {arg}")


def load_project(arg: str | Path, output_dir: str | Path | None = None) -> Project:
    pdir = resolve_project_dir(arg)
    data = load_json(pdir / "project.json")
    for key in ("slug", "output_name", "source_video", "subtitles", "profile", "output_dir", "chapters"):
        if key not in data:
            raise PipelineError(f"project.json missing required key '{key}' ({pdir})")
    profile = load_profile(data["profile"])
    out = Path(output_dir).resolve() if output_dir else workspace_path(data["output_dir"])
    chapters = [
        Chapter(
            id=c["id"],
            start=float(c["start_s"]),
            end=float(c["end_s"]),
            title_vi=c.get("title_vi", ""),
            kind=c.get("kind", "slide"),
            kicker=c.get("kicker", ""),
            headline=c.get("headline", ""),
            source_start=float(c["source_start_s"]) if "source_start_s" in c else None,
            source_end=float(c["source_end_s"]) if "source_end_s" in c else None,
        )
        for c in data["chapters"]
    ]
    return Project(dir=pdir, data=data, profile=profile, output_dir=out, chapters=chapters)


def validate_project(project: Project, formats: tuple[str, ...] = FORMATS, check_source: bool = True) -> list[str]:
    """Return a list of human-readable problems (empty list == valid)."""
    errors: list[str] = []
    chs = project.chapters
    if not chs:
        errors.append("project.json has no chapters")
        return errors
    seen: set[str] = set()
    for i, c in enumerate(chs):
        if c.id in seen:
            errors.append(f"duplicate chapter id: {c.id}")
        seen.add(c.id)
        if c.end <= c.start:
            errors.append(f"chapter {c.id}: end ({c.end}) must be greater than start ({c.start})")
        if i > 0 and abs(chs[i - 1].end - c.start) > 0.01:
            errors.append(f"chapters {chs[i - 1].id} -> {c.id} are not contiguous ({chs[i - 1].end} vs {c.start})")
    if abs(chs[0].start) > 0.01:
        errors.append(f"first chapter must start at 0.0 (got {chs[0].start})")
    for fmt in formats:
        project.fmt_cfg(fmt)
        for c in chs:
            if c.kind in ("chapter_card", "spoken_card"):
                if not c.headline:
                    errors.append(f"{c.kind} {c.id}: missing headline")
                continue
            scene = project.slides_dir(fmt) / f"{c.id}.scene.json"
            if not scene.is_file():
                errors.append(f"missing slide spec: {scene}")
    if not project.srt_path.is_file():
        errors.append(f"missing subtitles: {project.srt_path}")
    if check_source and not project.source_video.is_file():
        errors.append(f"missing source video: {project.source_video}")
    return errors


# ──────────────────────────────────────────────────────────────
# Process / ffprobe helpers
# ──────────────────────────────────────────────────────────────
def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if check and res.returncode != 0:
        tail = "\n".join((res.stderr or "").strip().splitlines()[-25:])
        raise PipelineError(f"Command failed ({res.returncode}): {' '.join(map(str, cmd[:6]))} ...\n{tail}")
    return res


def ffprobe_json(path: Path) -> dict[str, Any]:
    res = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], check=False)
    try:
        return json.loads(res.stdout or "{}")
    except json.JSONDecodeError:
        return {}


def media_duration(path: Path) -> float:
    info = ffprobe_json(path)
    try:
        return float(info["format"]["duration"])
    except (KeyError, ValueError):
        raise PipelineError(f"Cannot read duration of {path}")


def fmt_mmss(sec: float) -> str:
    m = int(sec // 60)
    return f"{m:02d}:{sec - m * 60:05.2f}"


# ──────────────────────────────────────────────────────────────
# SRT + ASS
# ──────────────────────────────────────────────────────────────
SRT_BLOCK_RE = re.compile(
    r"(\d+)\s*\r?\n"
    r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})\s*\r?\n"
    r"([\s\S]*?)(?=\r?\n\r?\n|\Z)"
)


@dataclass
class Cue:
    start: float
    end: float
    text: str


def _srt_seconds(ts: str) -> float:
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def parse_srt(path: Path) -> list[Cue]:
    raw = Path(path).read_text(encoding="utf-8-sig")
    return [Cue(_srt_seconds(m.group(2)), _srt_seconds(m.group(3)), " ".join(m.group(4).split())) for m in SRT_BLOCK_RE.finditer(raw)]


def cue_text_at(cues: list[Cue], t: float) -> str:
    if not cues:
        return ""
    for c in cues:
        if c.start <= t <= c.end:
            return c.text
    return min(cues, key=lambda c: min(abs(c.start - t), abs(c.end - t))).text


def wrap_preview(text: str, width: int, max_lines: int = 2) -> list[str]:
    lines = textwrap.wrap(text, width=width) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" ,.;:-—") + "…"
    return lines


def _ass_time(sec: float) -> str:
    cs = int(round(sec * 100))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, c = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def build_ass(srt_path: Path, ass_path: Path, sub_cfg: dict[str, Any]) -> Path:
    """Ironman charcoal-box English subtitles, positioned from the profile's subtitle block."""
    px, py = sub_cfg["play_res"]
    header = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {px}\nPlayResY: {py}\nWrapStyle: 0\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: IronSub,{sub_cfg['font']},{sub_cfg['font_size']},&H00FFFFFF,&H002C0CCF,&H2018181A,&H2018181A,"
        f"-1,0,0,0,100,100,{sub_cfg['spacing']},0,3,{sub_cfg['outline']},0,2,"
        f"{sub_cfg['margin_l']},{sub_cfg['margin_r']},{sub_cfg['margin_v']},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = [header]
    for cue in parse_srt(srt_path):
        lines.append(f"Dialogue: 0,{_ass_time(cue.start)},{_ass_time(cue.end)},IronSub,,0,0,0,,{cue.text}\n")
    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text("".join(lines), encoding="utf-8")
    return ass_path


def ffmpeg_filter_path(path: Path) -> str:
    """Escape a Windows path for use inside an ffmpeg filter argument."""
    return str(Path(path).resolve()).replace("\\", "/").replace(":", "\\:")


# ──────────────────────────────────────────────────────────────
# Layout check (annotation regions vs PiP / subtitle / safe drawing zone)
# ──────────────────────────────────────────────────────────────
@dataclass
class Issue:
    level: str  # "FAIL" | "WARN"
    where: str
    message: str


def _intersects(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def check_layout(scenes_dir: Path, fmt_cfg: dict[str, Any]) -> list[Issue]:
    """Every element region must stay clear of the PiP and subtitle boxes and inside the drawing zone."""
    issues: list[Issue] = []
    pip = tuple(fmt_cfg["pip"]["bbox"])
    sub = tuple(fmt_cfg["subtitle"]["reserved_bbox"])
    zx0, zy0, zx1, zy1 = fmt_cfg["draw_zone"]
    tol = fmt_cfg.get("tolerance_px", 0)
    files = sorted(Path(scenes_dir).glob("*.annotation.json"))
    if not files:
        issues.append(Issue("FAIL", str(scenes_dir), "no *.annotation.json found - run storyboard first"))
        return issues
    for f in files:
        ann = load_json(f)
        for el in ann.get("elements", []):
            r = el["region"]
            box = (r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"])
            where = f"{f.name.split('.')[0]}/{el['id']}"
            if _intersects(box, pip):
                issues.append(Issue("FAIL", where, f"overlaps PiP box {pip}: region {box}"))
            if _intersects(box, sub):
                issues.append(Issue("FAIL", where, f"overlaps subtitle zone {sub}: region {box}"))
            excess = max(zx0 - box[0], zy0 - box[1], box[2] - zx1, box[3] - zy1)
            if excess > tol:
                issues.append(Issue("FAIL", where, f"outside drawing zone by {excess:.0f}px (tolerance {tol}px): region {box}"))
    return issues
