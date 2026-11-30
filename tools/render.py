#!/usr/bin/env python3
"""CineVibe renderer.

Usage: render.py JOB_DIR BASE_VIDEO OUT_MP4 [--no-voice]

JOB_DIR/script.json holds the narration lines, hook, voice and mix settings.
BASE_VIDEO is the already-cut vertical 1080x1920 clip (original audio kept).
Narration is generated per line with edge-tts (Microsoft neural voices), the
original sound is ducked to `original_volume`, and short Sinhala captions are
burned in (Noto Sans Sinhala, fonts/ folder).
"""
import json, os, subprocess, sys, asyncio, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(os.path.dirname(HERE), "fonts")


def sh(*a):
    subprocess.run(a, check=True)


def dur(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", p], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


async def tts(text, voice, rate, path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(path)


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def ass_file(path, hook, cues, total):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Noto Sans Sinhala,64,&H0000D7FF,&H000000FF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,5,2,8,60,60,330,1
Style: Cap,Noto Sans Sinhala,58,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,5,2,2,70,70,520,1
Style: Brand,Noto Sans Sinhala,40,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,2,0,1,3,0,8,40,40,1500,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 0,{ts(0)},{ts(total)},Hook,,0,0,0,,{hook}",
          f"Dialogue: 0,{ts(0)},{ts(total)},Brand,,0,0,0,,CineVibe"]
    for s, e, t in cues:
        ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\fad(120,120)}}{t}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(ev) + "\n")


def main():
    job, base, out = sys.argv[1:4]
    no_voice = "--no-voice" in sys.argv
    cfg = json.load(open(os.path.join(job, "script.json"), encoding="utf-8"))
    work = os.path.join(job, "_tmp"); os.makedirs(work, exist_ok=True)
    total = dur(base)
    lines = cfg["lines"]; gap = 0.25; lead = 0.4
    cues, parts = [], []
    if no_voice:
        step = (total - lead) / len(lines)
        cues = [(lead + i * step, lead + (i + 1) * step - 0.1, l) for i, l in enumerate(lines)]
    else:
        rate = cfg.get("rate", "+0%")
        for attempt in range(4):
            parts = []
            for i, l in enumerate(lines):
                p = os.path.join(work, f"l{i}.mp3")
                asyncio.run(tts(l, cfg["voice"], rate, p)); parts.append((p, dur(p), l))
            speech = lead + sum(d for _, d, _ in parts) + gap * (len(parts) - 1)
            if speech <= total - 0.3:
                break
            rate = f"+{int(int(rate.strip('%+') or 0) + 8)}%"  # speed up until it fits
        t = lead
        for p, d, l in parts:
            cues.append((t, t + d, l)); t += d + gap
    ass = os.path.join(work, "caps.ass"); ass_file(ass, cfg["hook"], cues, total)
    vf = f"ass={ass}:fontsdir={FONTS}"
    vol = cfg.get("original_volume", 0.15)
    if no_voice:
        sh("ffmpeg", "-v", "error", "-y", "-i", base, "-vf", vf, "-af", f"volume={vol}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", out)
        return
    inputs, delays = [], []
    for i, (p, d, l) in enumerate(parts):
        inputs += ["-i", p]
        ms = int(cues[i][0] * 1000)
        delays.append(f"[{i+1}:a]adelay={ms}|{ms},volume=1.6[n{i}]")
    mix = ";".join(delays) + ";" + "".join(f"[n{i}]" for i in range(len(parts))) + \
        f"amix=inputs={len(parts)}:normalize=0[nar];" + \
        f"[0:a]volume={vol}[bg];[bg][nar]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]"
    sh("ffmpeg", "-v", "error", "-y", "-i", base, *inputs, "-filter_complex",
       f"[0:v]{vf}[v];{mix}", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
       "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-t", str(total), "-movflags", "+faststart", out)


if __name__ == "__main__":
    main()
