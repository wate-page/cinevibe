#!/bin/bash
# Usage: cut.sh SRC START DURATION OUT [reel|post]
# reel: 1080x1920 vertical with blurred background; post: 1280x720.
SRC="$1"; S="$2"; D="$3"; OUT="$4"; MODE="${5:-reel}"
if [ "$MODE" = reel ]; then
VF="split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5,eq=brightness=-0.15[bg];[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2,format=yuv420p"
ffmpeg -v error -y -ss "$S" -t "$D" -i "$SRC" -filter_complex "[0:v]$VF[v]" -map "[v]" -map 0:a:0 -ac 2 -c:v libx264 -preset veryfast -crf 20 -r 30 -c:a aac -b:a 160k "$OUT"
else
ffmpeg -v error -y -ss "$S" -t "$D" -i "$SRC" -map 0:v:0 -map 0:a:0 -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,format=yuv420p" -ac 2 -c:v libx264 -preset veryfast -b:v 850k -maxrate 1000k -bufsize 2000k -r 25 -c:a aac -b:a 96k "$OUT"
fi
