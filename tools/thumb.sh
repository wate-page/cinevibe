#!/bin/bash
# Usage: thumb.sh VIDEO_OR_RAW TIME OUT.jpg W H "TITLE LINE 1" ["LINE 2"]
# Best frame + big Sinhala title (libass renders Sinhala correctly).
set -e
SRC="$1"; T="$2"; OUT="$3"; W="$4"; H="$5"; L1="$6"; L2="$7"
FONTS="$(cd "$(dirname "$0")/../fonts" && pwd)"; A="$(mktemp --suffix .ass)"
FS=$(( H / 9 )); [ "$W" -lt "$H" ] && FS=$(( W / 8 ))
cat > "$A" <<ASS
[Script Info]
ScriptType: v4.00+
PlayResX: $W
PlayResY: $H

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T1,Noto Sans Sinhala,$FS,&H0000D7FF,&H000000FF,&H00000000,&HA0000000,1,0,0,0,100,100,0,0,1,$((FS/9)),$((FS/14)),2,40,40,$(( H/20 + FS*12/10 )),1
Style: T2,Noto Sans Sinhala,$((FS*8/10)),&H00FFFFFF,&H000000FF,&H00000000,&HA0000000,1,0,0,0,100,100,0,0,1,$((FS/10)),$((FS/14)),2,40,40,$(( H/20 )),1
Style: B,Noto Sans Sinhala,$((FS/2)),&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,2,0,1,3,0,9,30,30,30,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:10.00,T1,,0,0,0,,$L1
Dialogue: 0,0:00:00.00,0:00:10.00,T2,,0,0,0,,$L2
Dialogue: 0,0:00:00.00,0:00:10.00,B,,0,0,0,,CineVibe
ASS
ffmpeg -v error -y -ss "$T" -i "$SRC" -frames:v 1 -vf "scale=$W:$H:force_original_aspect_ratio=increase,crop=$W:$H,eq=contrast=1.12:saturation=1.15,vignette=PI/5,ass=$A:fontsdir=$FONTS" -q:v 2 "$OUT"
rm -f "$A"; echo "made $OUT"
