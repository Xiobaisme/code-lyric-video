#!/usr/bin/env bash
# Gabungkan potongan video dari render_video.py --from/--to, lalu tempel audio (opsional).
# Pakai: bash scripts/join_chunks.sh OUT.mp4 AUDIO|none OFFSET_DETIK part1.mp4 part2.mp4 ...
set -eu
OUT="$1"; AUDIO="$2"; OFFSET="$3"; shift 3
LIST="$(mktemp)"
for p in "$@"; do echo "file '$(realpath "$p")'" >> "$LIST"; done
if [ "$AUDIO" = "none" ]; then
  ffmpeg -v error -y -f concat -safe 0 -i "$LIST" -c copy -movflags +faststart "$OUT"
else
  TMP="$(mktemp --suffix=.mp4)"
  ffmpeg -v error -y -f concat -safe 0 -i "$LIST" -c copy "$TMP"
  DUR="$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$TMP")"
  FADE="$(python3 -c "print(max(float('$DUR')-0.9,0))")"
  ffmpeg -v error -y -i "$TMP" -ss "$OFFSET" -i "$AUDIO" -map 0:v -map 1:a \
    -af "afade=t=out:st=${FADE}:d=0.9" -c:v copy -c:a aac -b:a 192k -t "$DUR" -movflags +faststart "$OUT"
  rm -f "$TMP"
fi
rm -f "$LIST"
echo "gabungan -> $OUT"
