#!/usr/bin/env python3
"""
Align known song lyrics to sung audio.

faster-whisper supplies word timestamps; the displayed text always comes from the
lyric source (DOCX or TXT), so recognition errors never reach the screen.
Outputs (in --out-dir): lyrics.txt, <audio-stem>.whisper.json, lyrics.json,
lyrics.srt, lyrics.lrc, align-report.md.
"""

import argparse
import importlib.util
import json
import re
import sys
import unicodedata
import zipfile
from difflib import SequenceMatcher
from pathlib import Path
from xml.etree import ElementTree as ET

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MIN_WORD = 0.12          # seconds; shortest displayed word
LONG_GAP = 8.0           # anchors further apart than this are treated as an instrumental break
GAP_WORD = 0.35          # seconds per unanchored word placed next to an anchor across a long gap
UNMATCHED_ASR_REPORT = 3.0


# ---------- lyric source ----------

def nfc(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def docx_lines(path: Path) -> list[str]:
    """Paragraphs and soft breaks become lines; a paragraph end also ends a stanza."""
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    lines: list[str] = []
    for p in root.iter(f"{W_NS}p"):
        buf = [""]
        for el in p.iter():
            if el.tag == f"{W_NS}t":
                buf[-1] += el.text or ""
            elif el.tag in (f"{W_NS}br", f"{W_NS}cr"):
                buf.append("")
            elif el.tag == f"{W_NS}tab":
                buf[-1] += " "
        lines.extend(nfc(b) for b in buf)
        lines.append("")
    return lines


def parse_stanzas(raw_lines: list[str]) -> tuple[str | None, list[list[str]]]:
    stanzas: list[list[str]] = []
    cur: list[str] = []
    for line in raw_lines:
        if line:
            cur.append(line)
        elif cur:
            stanzas.append(cur)
            cur = []
    if cur:
        stanzas.append(cur)
    title = None
    if stanzas and len(stanzas[0]) == 1 and stanzas[0][0] == stanzas[0][0].upper():
        title = stanzas.pop(0)[0]
    return title, stanzas


def load_lyrics(path: Path) -> tuple[str | None, list[list[str]]]:
    if path.suffix.lower() == ".docx":
        raw = docx_lines(path)
    else:
        raw = [nfc(l) for l in path.read_text(encoding="utf-8").splitlines()]
    return parse_stanzas(raw)


def write_lyrics_txt(path: Path, title: str | None, stanzas: list[list[str]]) -> None:
    parts = ([title, ""] if title else []) + ["\n".join(s) + "\n" for s in stanzas]
    path.write_text("\n".join(parts).rstrip("\n") + "\n", encoding="utf-8")


# ---------- normalization ----------

def norm(token: str) -> str:
    t = unicodedata.normalize("NFC", token).lower()
    return "".join(ch for ch in t if ch.isalnum())


def fold(token: str) -> str:
    """Diacritic-free form; sung Vietnamese often loses tones in recognition."""
    t = norm(token).replace("đ", "d")
    return "".join(ch for ch in unicodedata.normalize("NFD", t) if not unicodedata.combining(ch))


# ---------- recognition ----------

def load_transcribe_helpers():
    spec = importlib.util.spec_from_file_location("transcribe_local", Path(__file__).with_name("transcribe-local.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HALLUCINATION_TRIGGERS = [
    "subscribe",
    "ghiền mì gõ",
    "lala school",
    "lalaschool",
    "video hấp dẫn",
    "đăng ký kênh",
]


def recognize(audio: Path, model_name: str, language: str, stanzas: list[list[str]], device_arg: str) -> dict:
    tl = load_transcribe_helpers()
    tl.register_windows_cuda_dlls()
    from faster_whisper import WhisperModel

    device, compute_type = tl.resolve_device_and_compute(device_arg, None)
    print(f"[align-lyrics] Loading '{model_name}' on {device} ({compute_type})...", file=sys.stderr)
    try:
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
    except Exception as exc:
        if device != "cuda":
            raise
        print(f"[align-lyrics] CUDA load failed ({exc}); falling back to CPU (int8)...", file=sys.stderr)
        device, compute_type = "cpu", "int8"
        model = WhisperModel(model_name, device=device, compute_type=compute_type)

    full_arr = tl.decode_audio_16k(audio)
    sr = 16000
    duration = round(len(full_arr) / sr, 3)
    flat_lines = [l for s in stanzas for l in s if l.strip()]

    window_s = 25.0
    hop_s = 15.0
    raw_words = []
    segs_out = []

    t = 0.0
    while t < duration:
        t_end = min(duration, t + window_s)
        chunk = full_arr[int(t * sr) : int(t_end * sr)]
        est_idx = int((t / duration) * len(flat_lines))
        prompt = " ".join(flat_lines[max(0, est_idx - 3) : min(len(flat_lines), est_idx + 6)])
        segments, _ = model.transcribe(
            chunk,
            language=language,
            word_timestamps=True,
            vad_filter=False,
            condition_on_previous_text=False,
            repetition_penalty=1.25,
            no_repeat_ngram_size=3,
            beam_size=5,
            initial_prompt=prompt,
            temperature=0.0,
        )
        for seg in segments:
            text_lower = seg.text.lower()
            if any(trig in text_lower for trig in HALLUCINATION_TRIGGERS):
                continue
            seg_start = round(t + seg.start, 3)
            seg_end = round(t + seg.end, 3)
            segs_out.append({"start": seg_start, "end": seg_end, "text": seg.text})
            print(f"[align-lyrics] {seg_start:7.2f}-{seg_end:7.2f} {seg.text.strip()}", file=sys.stderr)
            for w in seg.words or []:
                pieces = (w.word or "").split()
                if not pieces:
                    continue
                step = (w.end - w.start) / len(pieces)
                for k, piece in enumerate(pieces):
                    p_start = round(t + w.start + k * step, 3)
                    p_end = round(p_start + step, 3)
                    raw_words.append({"text": piece, "start": p_start, "end": p_end, "prob": round(w.probability, 3)})
        t += hop_s

    # Deduplicate words from overlapping windows: sort by start, drop near-duplicates within 0.25s having same text
    raw_words.sort(key=lambda w: (w["start"], -w["prob"]))
    deduped = []
    for w in raw_words:
        w_norm = fold(w["text"])
        if not w_norm:
            continue
        # if recently added same word within 0.8s, skip
        if deduped and fold(deduped[-1]["text"]) == w_norm and abs(w["start"] - deduped[-1]["start"]) < 0.8:
            continue
        deduped.append(w)

    return {
        "produced_by": f"faster-whisper ({model_name}, {device}/{compute_type}, windowed)",
        "language": language,
        "duration": duration,
        "segments": segs_out,
        "words": deduped,
    }
def align(stanzas: list[list[str]], asr_words: list[dict]):
    lines = []
    flat = []  # lyric words in order
    for si, stanza in enumerate(stanzas):
        for text in stanza:
            line = {"i": len(lines), "stanza": si, "text": text, "words": []}
            for tok in text.split(" "):
                w = {"text": tok, "start": None, "end": None, "matched": False}
                line["words"].append(w)
                if norm(tok):
                    flat.append(w)
            lines.append(line)

    asr = [w for w in asr_words if norm(w["text"])]
    a_keys = [fold(w["text"]) for w in flat]
    b_keys = [fold(w["text"]) for w in asr]
    used_asr = [False] * len(asr)
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a_keys, b_keys, autojunk=False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for i, j in zip(range(i1, i2), range(j1, j2)):
                flat[i]["start"], flat[i]["end"] = asr[j]["start"], asr[j]["end"]
                flat[i]["matched"] = tag == "equal"
                used_asr[j] = True

    if not any(w["start"] is not None for w in flat):
        raise SystemExit("[align-lyrics] No lyric word matched the recognition; cannot align.")

    # Unanchored ASR runs (possible repeated sections not in the lyric source).
    unmatched_runs, run = [], []
    for j, w in enumerate(asr):
        if not used_asr[j]:
            run.append(w)
        if (used_asr[j] or j == len(asr) - 1) and run:
            if run[-1]["end"] - run[0]["start"] >= UNMATCHED_ASR_REPORT:
                unmatched_runs.append({"start": run[0]["start"], "end": run[-1]["end"], "text": " ".join(x["text"] for x in run)})
            run = []

    interpolate(flat, lines)
    enforce_monotonic(flat)

    # Punctuation-only tokens (e.g. "...") ride on their neighbour.
    for line in lines:
        prev = None
        for w in line["words"]:
            if w["start"] is None:
                ref = prev or next(x for x in line["words"] if x["start"] is not None)
                w["start"], w["end"] = ref["end"], ref["end"]
            prev = w
        line["start"] = line["words"][0]["start"]
        line["end"] = max(w["end"] for w in line["words"])
    return lines, unmatched_runs


def interpolate(flat: list[dict], lines: list[dict]) -> None:
    line_of = {id(w): line["i"] for line in lines for w in line["words"]}
    n = len(flat)
    i = 0
    while i < n:
        if flat[i]["start"] is not None:
            i += 1
            continue
        j = i
        while j < n and flat[j]["start"] is None:
            j += 1
        run = flat[i:j]
        prev = flat[i - 1] if i > 0 else None
        nxt = flat[j] if j < n else None
        if prev and nxt and nxt["start"] - prev["end"] <= LONG_GAP:
            spread(run, prev["end"], nxt["start"])
        else:
            prev_line = line_of[id(prev)] if prev else None
            head = [w for w in run if prev and line_of[id(w)] == prev_line] if nxt else run if prev else []
            tail = run[len(head):]
            if head:
                t0 = prev["end"]
                limit = nxt["start"] if nxt else t0 + GAP_WORD * len(head)
                spread(head, t0, min(t0 + GAP_WORD * len(head), limit))
            if tail:
                t1 = nxt["start"]
                floor = head[-1]["end"] if head else (prev["end"] if prev else 0.0)
                spread(tail, max(t1 - GAP_WORD * len(tail), floor), t1)
        i = j


def spread(words: list[dict], t0: float, t1: float) -> None:
    weights = [max(len(norm(w["text"])), 1) for w in words]
    total = sum(weights)
    span = max(t1 - t0, 0.0)
    t = t0
    for w, wt in zip(words, weights):
        d = span * wt / total
        w["start"], w["end"] = round(t, 3), round(t + d, 3)
        t += d


def enforce_monotonic(flat: list[dict]) -> None:
    for k in range(1, len(flat)):
        flat[k]["start"] = round(max(flat[k]["start"], flat[k - 1]["start"] + 0.05), 3)
    for k, w in enumerate(flat):
        end = max(w["end"], w["start"] + MIN_WORD)
        if k + 1 < len(flat):
            end = min(end, flat[k + 1]["start"])
        w["end"] = round(max(end, w["start"] + 0.05), 3)


# ---------- outputs ----------

def ts(t: float, sep: str = ",") -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def write_outputs(out_dir: Path, title, lines, duration, recog, unmatched_runs) -> dict:
    payload = {
        "title": title,
        "duration": duration,
        "offset": 0,
        "aligned_with": recog["produced_by"],
        "lines": lines,
    }
    (out_dir / "lyrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    srt = []
    for k, line in enumerate(lines):
        end = line["end"] + 1.0
        if k + 1 < len(lines):
            end = min(end, lines[k + 1]["start"])
        srt.append(f"{k + 1}\n{ts(line['start'])} --> {ts(max(end, line['end']))}\n{line['text']}\n")
    (out_dir / "lyrics.srt").write_text("\n".join(srt), encoding="utf-8")

    lrc = [f"[ti:{title}]"] if title else []
    for line in lines:
        m, s = divmod(line["start"], 60)
        lrc.append(f"[{int(m):02d}:{s:05.2f}]{line['text']}")
    (out_dir / "lyrics.lrc").write_text("\n".join(lrc) + "\n", encoding="utf-8")

    all_words = [w for l in lines for w in l["words"] if norm(w["text"])]
    matched = sum(w["matched"] for w in all_words)
    ratio = matched / len(all_words)
    rep = [
        f"# Lyric alignment report{f' - {title}' if title else ''}",
        "",
        f"- Recognition: {recog['produced_by']}",
        f"- Words matched exactly: {matched}/{len(all_words)} ({ratio:.0%})",
        f"- Lines: {len(lines)}; first vocal at {lines[0]['start']:.2f}s; last line ends {lines[-1]['end']:.2f}s; audio {duration:.2f}s",
        "",
        "## Unmatched recognition runs (>= 3s)",
        "",
    ]
    rep += [f"- {r['start']:.2f}-{r['end']:.2f}s: {r['text']}" for r in unmatched_runs] or ["- none"]
    rep += ["", "## Lines", "", "| # | start | end | match | text |", "|---|---|---|---|---|"]
    low = 0
    for line in lines:
        ws = [w for w in line["words"] if norm(w["text"])]
        r = sum(w["matched"] for w in ws) / len(ws)
        low += r < 0.5
        flag = " ⚠" if r < 0.5 else ""
        rep.append(f"| {line['i'] + 1} | {line['start']:.2f} | {line['end']:.2f} | {r:.0%}{flag} | {line['text']} |")
    rep.insert(5, f"- Low-confidence lines (<50% matched): {low}")
    (out_dir / "align-report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    return {"ratio": ratio, "low": low, "unmatched_runs": len(unmatched_runs)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Align known lyrics to a song with faster-whisper word timestamps")
    ap.add_argument("audio", help="Song audio file")
    ap.add_argument("--lyrics", required=True, help="Lyric source (.docx or UTF-8 .txt; blank line between stanzas)")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--language", default="vi")
    ap.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto")
    ap.add_argument("--extract-only", action="store_true", help="Only write lyrics.txt from the lyric source")
    ap.add_argument("--reuse-whisper", action="store_true", help="Reuse <audio-stem>.whisper.json instead of re-running recognition")
    args = ap.parse_args()

    audio = Path(args.audio).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    title, stanzas = load_lyrics(Path(args.lyrics).resolve())
    if not stanzas:
        raise SystemExit("[align-lyrics] Lyric source has no lines.")
    write_lyrics_txt(out_dir / "lyrics.txt", title, stanzas)
    n_lines = sum(len(s) for s in stanzas)
    print(f"[align-lyrics] lyrics: {n_lines} lines, {len(stanzas)} stanzas, title={title!r}")
    if args.extract_only:
        return

    whisper_path = out_dir / f"{audio.stem}.whisper.json"
    if args.reuse_whisper and whisper_path.is_file():
        recog = json.loads(whisper_path.read_text(encoding="utf-8"))
    else:
        if not audio.is_file():
            raise SystemExit(f"[align-lyrics] audio not found: {audio}")
        recog = recognize(audio, args.model, args.language, stanzas, args.device)
        whisper_path.write_text(json.dumps(recog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    duration = load_transcribe_helpers().probe_duration(audio) or recog["duration"]
    lines, unmatched_runs = align(stanzas, recog["words"])
    stats = write_outputs(out_dir, title, lines, round(duration, 3), recog, unmatched_runs)
    print(
        f"[align-lyrics] ok | matched {stats['ratio']:.0%} | low-confidence lines {stats['low']} | "
        f"unmatched runs {stats['unmatched_runs']} | {out_dir / 'lyrics.json'}"
    )


if __name__ == "__main__":
    main()
