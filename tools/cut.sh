#!/bin/bash
# Usage: cut.sh SRC OUT MODE SHOT [SHOT...]
#   MODE: reel (1080x1920 vertical) or post (1280x720)
#   SHOT: START:DURATION in seconds, e.g. 447:4 452.5:3.5  (keep shots short, 2-5 s)
# Every shot gets a slow push-in zoom (1.00 -> 1.12). Original audio is dropped
# (the narration replaces it). Shots are joined into one silent clip.
set -e
SRC="$1"; OUT="$2"; MODE="$3"; shift 3
TMP="$(mktemp -d)"; i=0; : > "$TMP/list.txt"
for SHOT in "$@"; do
  S="${SHOT%%:*}"; D="${SHOT##*:}"
  if [ "$MODE" = reel ]; then
    # blurred full-frame background + bigger zoomed centre crop of the scene
    VF="setpts=PTS-STARTPTS,split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5,eq=brightness=-0.2[bg];[b]scale=-2:1000,crop=1080:1000,scale=w='trunc(1080*(1+0.12*t/$D)/2)*2':h=-2:eval=frame,crop=1080:1000[fg];[bg][fg]overlay=0:(H-h)/2,fps=30,format=yuv420p"
    W=1080; H=1920
  else
    VF="setpts=PTS-STARTPTS,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,scale=w='trunc(1280*(1+0.12*t/$D)/2)*2':h=-2:eval=frame,crop=1280:720,fps=25,format=yuv420p"
    W=1280; H=720
  fi
  ffmpeg -v error -y -ss "$S" -t "$D" -i "$SRC" -an -sn -dn -map_chapters -1 -map_metadata -1 -filter_complex "[0:v]$VF[v]" -map "[v]" \
    -c:v libx264 -preset veryfast -crf 20 -video_track_timescale 15360 -avoid_negative_ts make_zero "$TMP/s$i.mp4"
  echo "file '$TMP/s$i.mp4'" >> "$TMP/list.txt"; i=$((i+1))
done
ffmpeg -v error -y -f concat -safe 0 -i "$TMP/list.txt" -c:v libx264 -preset veryfast -crf 20 -movflags +faststart "$OUT"
echo "made $OUT from $i shots"
