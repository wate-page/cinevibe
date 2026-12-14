#!/usr/bin/env python3
"""CineVibe story-summary cards (owner, 15 Dec 2026): readable Sinhala image cards for a finished show.

Usage: summary_cards.py CARDS.json OUTDIR
CARDS.json = {"show": "<Sinhala show name>", "cards": [{"image": "frame.jpg", "title": "...", "body": "..."}, ...]}
Each card: 1080x1350 JPEG, frame on top (1080x760, centre crop), dark panel with a yellow title and
white body text (Noto Sans Sinhala via libass, so Sinhala shapes correctly), "<show> - සම්පූර්ණ කතාව",
page number k/n and CineVibe brand. Keep a body to ~3-5 short sentences (about 150-230 characters).
"""
import json, os, subprocess, sys

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")


def card(img, title, body, head, k, n, out):
    ass = out + ".ass"
    with open(ass, "w", encoding="utf-8") as f:
        f.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1350
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Head,Noto Sans Sinhala,34,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,3,10,0,7,36,36,30,1
Style: Brand,Noto Sans Sinhala,34,&H0000D7FF,&H000000FF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,3,10,0,9,36,36,30,1
Style: Title,Noto Sans Sinhala,68,&H0000D7FF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,60,60,800,1
Style: Body,Noto Sans Sinhala,52,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,56,56,910,1
Style: Page,Noto Sans Sinhala,30,&H00AAAAAA,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,3,60,60,34,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Head,,0,0,0,,{head} - සම්පූර්ණ කතාව
Dialogue: 0,0:00:00.00,0:00:05.00,Brand,,0,0,0,,CineVibe
Dialogue: 0,0:00:00.00,0:00:05.00,Title,,0,0,0,,{title}
Dialogue: 0,0:00:00.00,0:00:05.00,Body,,0,0,0,,{{\\q0}}{body}
Dialogue: 0,0:00:00.00,0:00:05.00,Page,,0,0,0,,{k} / {n}
""")
    vf = (f"[1:v]scale=1080:760:force_original_aspect_ratio=increase,crop=1080:760,eq=contrast=1.08:saturation=1.1[f];"
          f"[0:v][f]overlay=0:0,drawbox=x=0:y=760:w=1080:h=6:color=0xFFD700@1:t=fill,ass={ass}:fontsdir={FONTS}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x101418:s=1080x1350:d=1",
                    "-i", img, "-filter_complex", vf, "-frames:v", "1", "-q:v", "2", out], check=True)
    os.remove(ass)


def main():
    cfg = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    n = len(cfg["cards"]); base = os.path.dirname(os.path.abspath(sys.argv[1]))
    for k, c in enumerate(cfg["cards"], 1):
        img = c["image"] if os.path.isabs(c["image"]) else os.path.join(base, c["image"])
        o = os.path.join(out, f"{cfg.get('prefix', 'card')}_{k}.jpg")
        card(img, c["title"], c["body"], cfg["show"], k, n, o); print("made", o)


if __name__ == "__main__":
    main()
