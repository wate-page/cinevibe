#!/usr/bin/env python3
"""CineVibe long-video renderer (section-synced narration).

Usage: render_post.py JOB_DIR CLIPS_DIR OUT_MP4 [--no-voice]

JOB_DIR/script.json has "sections": [{"clips": ["000.mp4", ...], "lines": [...]}, ...]
(clips = silent zoomed shots from tools/cut.sh in CLIPS_DIR, story order).
Voice: JOB_DIR/voice/s{i}.wav per section (Google AI Studio, voice Kore).
Each section is slowed (up to 1.3x) or trimmed so its pictures last as long as its narration,
which keeps the narration on the matching scenes. Captions are timed per section.
Original sound is muted; narration is the only audio.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import dur, ass_file, FONTS  # noqa: E402


def sh(*a):
    subprocess.run(a, check=True)


def main():
    job, clips, out = sys.argv[1:4]
    no_voice = "--no-voice" in sys.argv
    cfg = json.load(open(os.path.join(job, "script.json"), encoding="utf-8"))
    work = os.path.join(job, "_tmp"); os.makedirs(work, exist_ok=True)
    lead, tail = 0.35, 0.6
    t, cues, vparts, aparts = 0.0, [], [], []
    for i, sec in enumerate(cfg["sections"]):
        lst = os.path.join(work, f"s{i}.txt")
        with open(lst, "w") as f:
            for c in sec["clips"]:
                f.write(f"file '{os.path.abspath(os.path.join(clips, c))}'\n")
        v = os.path.join(work, f"s{i}.mp4")
        sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", v)
        vd = dur(v)
        if no_voice:
            ad, factor = vd - lead - tail, 1.0
        else:
            w = os.path.join(job, "voice", f"s{i}.wav")
            a = os.path.join(work, f"a{i}.wav")  # trim silence at both ends
            sh("ffmpeg", "-v", "error", "-y", "-i", w, "-af",
               "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
               "silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=44100", "-ac", "1", a)
            ad = dur(a)
            factor = min(1.3, max(1.0, (ad + lead + tail) / vd))
        need = ad + lead + tail if not no_voice else vd
        sv = os.path.join(work, f"sv{i}.mp4")
        # longer narration: slow the shots (max 1.3x); shorter: drop the end of the section
        sh("ffmpeg", "-v", "error", "-y", "-i", v, "-vf", f"setpts={factor:.4f}*PTS,fps=25", "-an",
           "-t", f"{min(need, vd * factor):.3f}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", sv)
        sd = dur(sv)
        n = sum(len(l) for l in sec["lines"]); s = t + lead
        for l in sec["lines"]:
            e = s + ad * len(l) / n; cues.append((s, e - 0.05, l)); s = e
        if not no_voice:  # pad narration to the section length
            pa = os.path.join(work, f"pa{i}.wav")
            sh("ffmpeg", "-v", "error", "-y", "-i", a, "-af",
               f"adelay={int(lead*1000)}:all=1,apad=whole_dur={sd:.3f}", "-ar", "44100", "-ac", "1", pa)
            aparts.append(pa)
        vparts.append(sv); t += sd
    lst = os.path.join(work, "all.txt")
    with open(lst, "w") as f:
        f.write("".join(f"file '{os.path.abspath(p)}'\n" for p in vparts))
    base = os.path.join(work, "base.mp4")
    sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base)
    total = dur(base)
    ass = os.path.join(work, "caps.ass"); ass_file(ass, cfg["hook"], cues, total, landscape=True)
    vf = f"ass={ass}:fontsdir={FONTS}"
    # ~1.0 Mbit/s video keeps a 10-15 min 720p file well under 95 MB
    venc = ["-c:v", "libx264", "-preset", "medium", "-b:v", "950k", "-maxrate", "1400k", "-bufsize", "2800k"]
    if no_voice:
        sh("ffmpeg", "-v", "error", "-y", "-i", base, "-vf", vf, "-an", *venc, "-movflags", "+faststart", out)
        return
    alst = os.path.join(work, "aall.txt")
    with open(alst, "w") as f:
        f.write("".join(f"file '{os.path.abspath(p)}'\n" for p in aparts))
    sh("ffmpeg", "-v", "error", "-y", "-i", base, "-f", "concat", "-safe", "0", "-i", alst,
       "-filter_complex", f"[0:v]{vf}[v];[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]", "-map", "[v]", "-map", "[a]",
       *venc, "-c:a", "aac", "-b:a", "96k", "-t", f"{total:.3f}", "-movflags", "+faststart", out)


if __name__ == "__main__":
    main()
