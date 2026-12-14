#!/usr/bin/env python3
"""CineVibe renderer.

Usage: render.py JOB_DIR BASE_VIDEO OUT_MP4 [--no-voice]

JOB_DIR/script.json holds the narration lines, hook, voice and mix settings.
BASE_VIDEO is the already-cut vertical 1080x1920 clip (silent; zoomed short shots from cut.sh).
Narration: Google AI Studio WAVs (tts=aistudio, voice Kore) or per line with edge-tts,
the original sound is muted, and short Sinhala captions are burned in (Noto Sans Sinhala, fonts/ folder).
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


def _balanced(text, n):
    """split one clause into k near-equal word groups (k = fewest pieces <= n chars)"""
    words = text.split()
    k = max(1, -(-len(text) // n))
    while True:
        target, out, cur = len(text) / k, [], ""
        for w in words:
            if cur and len(cur) + 1 + len(w) > target * 1.15 and len(out) < k - 1:
                out.append(cur); cur = w
            else:
                cur = (cur + " " + w).strip()
        out.append(cur)
        if all(len(o) <= n for o in out) or k > len(words): return out
        k += 1


def chunks(text, n):
    """clean captions (owner, 14 Dec 2026): never run one sentence into the next.
    Split at sentence ends (. ? !) first, then at commas, then into balanced word groups;
    a very short sentence joins its neighbour only when both fit on one caption."""
    import re
    sents = [s.strip() for s in re.split(r'(?<=[.?!])\s+', text.strip()) if s.strip()]
    pieces = []
    for s in sents:
        if len(s) <= n:
            pieces.append(s); continue
        clauses = [c.strip() for c in re.split(r'(?<=,)\s+', s) if c.strip()]
        cur = ""
        for c in clauses:
            if cur and len(cur) + 1 + len(c) <= n:
                cur += " " + c
            else:
                if cur: pieces.extend(_balanced(cur, n) if len(cur) > n else [cur])
                cur = c
        if cur: pieces.extend(_balanced(cur, n) if len(cur) > n else [cur])
    out = []
    for p in pieces:  # glue tiny sentences ("ඉවරයි.") to the previous caption if they fit
        if out and (len(p) < 12 or len(out[-1]) < 12) and len(out[-1]) + 1 + len(p) <= n:
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def ass_file(path, hook, cues, total, landscape=False):
    if landscape:
        res = "PlayResX: 1280\nPlayResY: 720"
        styles = """Style: Hook,Noto Sans Sinhala,34,&H0000D7FF,&H000000FF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,3,1,7,30,30,22,1
Style: Cap,Noto Sans Sinhala,40,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,3,1,2,60,60,36,1
Style: Brand,Noto Sans Sinhala,28,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,2,0,1,2,0,9,30,30,22,1"""
    else:
        res = "PlayResX: 1080\nPlayResY: 1920"
        styles = """Style: Hook,Noto Sans Sinhala,64,&H0000D7FF,&H000000FF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,5,2,8,60,60,250,1
Style: Cap,Noto Sans Sinhala,58,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,5,2,2,70,70,560,1
Style: Brand,Noto Sans Sinhala,40,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,2,0,1,3,0,8,40,40,150,1"""
    n = 42 if landscape else 26
    short = []
    for s, e, t in cues:  # short captions: split long lines, time by character share
        cs = chunks(t, n); L = sum(len(c) for c in cs); a = s
        for c in cs:
            b = a + (e - s) * len(c) / L; short.append((a, b - 0.03, c)); a = b
    cues = short
    head = f"""[Script Info]
ScriptType: v4.00+
{res}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{styles}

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
    lines = cfg.get("lines") or [l for p in cfg.get("parts", []) for l in p["lines"]]; gap = 0.25; lead = 0.4
    cues, parts = [], []
    if no_voice:
        step = (total - lead) / len(lines)
        cues = [(lead + i * step, lead + (i + 1) * step - 0.1, l) for i, l in enumerate(lines)]
    elif cfg.get("tts") == "aistudio":
        # Narration made in Google AI Studio (gemini-2.5-flash-preview-tts, voice cfg["voice"], e.g. Kore)
        # and downloaded as WAV. Either one file per line (JOB/voice/l{i}.wav) or
        # cfg["parts"] = [{"wav": "voice/p0.wav", "lines": [...]}, ...]; captions inside a part are
        # timed by character share of the part's length.
        t = lead
        if cfg.get("parts"):
            for part in cfg["parts"]:
                p = os.path.join(job, part["wav"])
                tp = os.path.join(work, os.path.basename(p) + ".trim.wav")
                sh("ffmpeg", "-v", "error", "-y", "-i", p, "-af",
                   "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                   "silenceremove=start_periods=1:start_threshold=-45dB,areverse", tp)
                d = dur(tp); n = sum(len(l) for l in part["lines"]); s = t
                for l in part["lines"]:
                    e = s + d * len(l) / n; cues.append((s, e - 0.05, l)); s = e
                parts.append((tp, d, None)); t += d + gap
        else:
            for i, l in enumerate(lines):
                p = os.path.join(job, "voice", f"l{i}.wav"); d = dur(p)
                parts.append((p, d, l)); cues.append((t, t + d, l)); t += d + gap
        if t - gap > total - 0.3:
            sys.exit(f"narration {t - gap:.1f}s is longer than video {total:.1f}s - shorten lines or add shots")
        if cfg.get("parts"):
            # one audio input per part: delay by its start time
            starts, t = [], lead
            for _, d, _ in parts:
                starts.append(t); t += d + gap
            cues_audio = starts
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
    ass = os.path.join(work, "caps.ass")
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                         "-of", "csv=p=0", base], capture_output=True, text=True).stdout.strip().split(",")
    ass_file(ass, cfg["hook"], cues, total, landscape=int(wh[0]) > int(wh[1]))
    vf = f"ass={ass}:fontsdir={FONTS}"
    if no_voice:
        sh("ffmpeg", "-v", "error", "-y", "-i", base, "-vf", vf, "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-movflags", "+faststart", out)
        return
    inputs, delays = [], []
    for i, (p, d, l) in enumerate(parts):
        inputs += ["-i", p]
        ms = int((cues_audio[i] if cfg.get("parts") else cues[i][0]) * 1000)
        delays.append(f"[{i+1}:a]aresample=44100,adelay={ms}|{ms}[n{i}]")
    # original sound is muted: the Sinhala narration is the only audio
    mix = ";".join(delays) + ";" + "".join(f"[n{i}]" for i in range(len(parts))) + \
        f"amix=inputs={len(parts)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,apad[a]"
    sh("ffmpeg", "-v", "error", "-y", "-i", base, *inputs, "-filter_complex",
       f"[0:v]{vf}[v];{mix}", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
       "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-t", str(total), "-movflags", "+faststart", out)


if __name__ == "__main__":
    main()
