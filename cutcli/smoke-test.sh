#!/usr/bin/env bash
# Smoke test: build a small CapCut draft from local files only, into ./test-drafts.
set -euo pipefail
cd "$(dirname "$0")"
export CUT_DRAFTS_DIR="$(cygpath -w "$PWD/test-drafts")"
M="$(cygpath -m "$PWD/test-media")"
mkdir -p test-drafts test-media

ffmpeg -v error -y -f lavfi -i "color=c=#2b3a55:s=1920x1080" -frames:v 1 test-media/a.png
ffmpeg -v error -y -f lavfi -i "color=c=#d9532f:s=1920x1080" -frames:v 1 test-media/b.png
ffmpeg -v error -y -f lavfi -i "sine=frequency=440:duration=6" -c:a libmp3lame test-media/tone.mp3

cat > test-media/images.json <<EOF
[
  {"imageUrl": "$M/a.png", "width": 1920, "height": 1080, "start": 0, "end": 3000000,
   "inAnimation": "渐显", "inAnimationDuration": 500000, "transition": "叠化", "transitionDuration": 500000},
  {"imageUrl": "$M/b.png", "width": 1920, "height": 1080, "start": 3000000, "end": 6000000}
]
EOF
cat > test-media/captions.json <<'EOF'
[
  {"text": "Thử bản nháp CapCut từ cutcli", "start": 0, "end": 3000000,
   "inAnimation": "渐显", "inAnimationDuration": 400000},
  {"text": "Chữ tiếng Việt có dấu hiển thị đúng không?", "start": 3000000, "end": 6000000}
]
EOF
cat > test-media/audio.json <<EOF
[{"audioUrl": "$M/tone.mp3", "duration": 6000000, "start": 0, "end": 6000000, "volume": 0.3}]
EOF

OUT=$(npx --no-install cut draft create --width 1920 --height 1080)
echo "$OUT"
ID=$(node -e "console.log(JSON.parse(process.argv[1]).draftId)" "$OUT")
npx --no-install cut images add "$ID" --image-infos "@test-media/images.json"
npx --no-install cut captions add "$ID" --captions "@test-media/captions.json" --font-size 8 --bold --text-color "#FFFFFF" --transform-y -0.6
npx --no-install cut audios add "$ID" --audio-infos "@test-media/audio.json"
npx --no-install cut draft info "$ID" --pretty
echo "DRAFT_ID=$ID"
