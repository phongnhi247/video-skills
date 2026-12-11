---
name: cut-mistakes
description: "Agent 2 of the video editing pipeline. Finds and removes spoken mistakes — stutters, repeated words, false starts, and retakes (re-recorded lines) — from a talking-head recording. Use after cut-silences, when asked to cut mistakes, remove stutters / repeats / filler restarts, clean up flubs, or keep the best take. Works review-gated: it proposes every cut with context and a reason for approval, then renders only the approved cuts via ffmpeg. Requires a word-level transcript."
---

# Cut Mistakes & Repeats (Pipeline Agent 2)

Second step of the automated edit, run after **cut-silences**. It removes the things a human editor cuts on a second pass: stutters ("the the", "I- I-"), immediately repeated words, false starts (an abandoned phrase that restarts), and retakes (a line re-recorded — keep the clean take, drop the botched one).

Deciding what counts as a mistake is **judgment, not a formula** — emphatic repetition ("never, never") and rhetorical doubling ("the first piece is, is this…") look identical to a stutter mechanically. So this agent is **review-gated by default**: it surfaces candidates with full context; the agent (and the user) decide; only approved cuts are rendered.

## When to use

- "cut the mistakes", "remove stutters / repeats", "clean up the flubs", "keep the best take", "cut false starts"
- As the second stage of the master edit workflow, on cut-silences' output.

## The three-part flow

### 1. Find candidates (mechanical)

```bash
# Python 3-Layer Acoustic & Retake Detector (khuyến nghị cho video tiếng Việt & chống nuốt chữ):
python scripts/detect-retakes.py <raw-video> [--output cuts.json] [--fillers] [--cat-dir assets/]

# Tùy chọn trực tiếp render video sạch với 20ms Crossfade, Dual-Mono và chuẩn EBU R128 (-16 LUFS):
python scripts/detect-retakes.py <raw-video> --apply assets/clean.mp4 --dual-mono --loudnorm

# Hoặc dùng candidate finder cũ bằng Node.js:
node .claude/skills/cut-mistakes/scripts/find-cut-candidates.mjs \
  <silence-transcript.json> --out-dir video-projects/<slug>/assets
```

Input is normally Agent 1's `<stem>.silence-transcript.json`, so cuts land on the already-silenced timeline. Writes:

- `<stem>.cut-candidates.json` — structured candidates (type, confidence, proposed `cut` range, `removes`/`keeps` text, context, recommendation)
- `<stem>.cut-candidates.md` — readable proposal

Candidate types: `stutter` (immediate word repeat), `retake` (duplicate/near-duplicate segment via Jaccard similarity), `false_start` (short abandoned phrase that restarts).

### 2. Review (the gate — REQUIRED)

Read each candidate **in context** and decide keep-or-cut. The mechanical detector cannot tell intentional emphasis/rhetoric from a real flub, so do not trust `recommend` blindly — read `removes` + `context`. Common false positives: emphatic repetition ("it's never, never hands-off"), copula-then-question ("the piece is, is this…"), listing.

Present the candidates to the user with a recommendation per item; collect approvals. Write the approved cuts to a file:

```json
{ "cuts": [ { "start": 100.93, "end": 101.06, "reason": "I- false start" }, ... ] }
```

(`start`/`end` in seconds on the input transcript/video timeline. You can widen a candidate's range — e.g. for a retake, cut from the botched take's start to the clean restart.)

### 2b. Stumble audit on every rendered cut (REQUIRED before handing it over)

Whisper hides a spoken restart: it merges "đầu tiên bạn sẽ… đầu tiên bạn sẽ tìm" into one stretched word and keeps only one copy, and re-transcribing the finished cut in one pass drops the repeat again. So neither the raw transcript nor a whole-cut transcription proves a cut is clean (ví dụ thật: "bạn sẽ" and "Ctrl" were said twice across two splices and both checks read clean). The workspace already has the detector for this, built after an earlier project; use it, do not write a new one:

```bash
python scripts/stumble-check/detect_stumbles.py <rendered-cut.mp4> -o <cut>.stumbles.json
```

Signal 1 (SWALLOWED-WORD: a word ≥ 0.9 s with an energy dip inside) caught both video 4 repeats. Signal 2 splits on pauses ≥ 0.22 s and transcribes each burst alone. Its SHORT-GARBLED-TAKE flag is often Whisper inventing "cảm ơn các bạn đã theo dõi" for a lone 0.5 s word, so confirm it by re-transcribing about 4 s around it. Resolve every SWALLOWED-WORD and PREFIX/TAIL flag, then re-render and re-run until clean. When choosing takes, also treat any raw-transcript word longer than about 1 s as a hidden restart until loudness proves it is a pause.

### 3. Apply approved cuts

```bash
node .claude/skills/cut-mistakes/scripts/apply-cuts.mjs \
  <silence-transcript.json> --cuts approved-cuts.json \
  --video video-projects/<slug>/assets/edited-silenced.mp4 \
  --output video-projects/<slug>/assets/edited-clean.mp4 --apply
```

### 4. Face & Platform Safe-Zone Layout (Subtitle Alignment)

Tự động quét khuôn mặt bằng **YuNet ONNX** (chạy GPU/CPU offline trên Windows) và tính toán vùng an toàn cho phụ đề để không đè cằm/miệng và không bị che bởi giao diện TikTok / Reels / Shorts:

```bash
# Quét trọn gói 1 lệnh (Cắt 6 khung mẫu -> Dò mặt -> Tính layout Safe-zone -> Tạo ảnh Preview):
python scripts/detect-face-safezone.py run <clean-video> --platform tiktok,shorts [--style chuan|ngan]

# Xem kết quả kiểm tra trực quan tại:
# output/safezone/<tên-video>/xem-truoc-layout.png
```

Writes the EDL, a re-timed `<stem>.mistakes-transcript.json` (feeds the motion-graphics agent + `validate-beat-sync.mjs`), a decisions log, and — with `--apply` — the cut video (ffmpeg trim+concat, A/V in sync). Drop `--apply` for a dry run.

## Reviewing the result

Use the shared review tool to eyeball the cuts and spot-check boundaries:

```bash
node scripts/build-edl-review.mjs <stem>.mistakes-edl.json \
  --original video-projects/<slug>/assets/edited-silenced.mp4 \
  --edited   video-projects/<slug>/assets/edited-clean.mp4 \
  --output   video-projects/<slug>/assets/mistakes-review.html
npx serve . -p 8080 -n
```

## Notes

- A very clean delivery may yield few or zero real cuts — that's a valid outcome; don't cut natural speech to hit a quota.
- Cuts between two spoken words are hard joins. They're usually clean for stutters/false starts; for tighter audio a 20-30ms fade can be added later.
- Hand the `mistakes-transcript.json` + the clean video to **Agent 3 (motion graphics / tiered cards)**.
