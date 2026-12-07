#!/usr/bin/env python3
"""CineVibe Sinhala DUB renderer (scene dubbing).

Usage: render_dub.py PLAN.py PART(P1|P2) VOICE_DIR RAW_DIR OUT.mp4 HOOK

PLAN.py defines P1/P2 = list of segments:
  narr: dict(id, type='narr', file='r_A_L', a, b, text)              -> narrator take VOICE_DIR/<id>_K.wav over source a..b
  dub:  dict(id, type='dub',  file='r_A_L', a, b, lines=[(t, voice, text), ...])
        each voice's lines were generated as ONE take VOICE_DIR/<id>_<voice>.wav (lines separated by long pauses);
        the take is split at its N-1 longest pauses and each line is placed at its subtitle time t (source seconds).
Raw files are stream copies starting at the keyframe before A: raw_start = A - (duration - L).
Original sound is muted; Sinhala voices + Sinhala captions only.
"""
import os, re, sys, json, subprocess, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import ass_file, FONTS  # noqa: E402

def sh(*a): subprocess.run(a, check=True)
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True, check=True).stdout.strip())
def silences(w, th=-40, d=0.2):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", w, "-af", f"silencedetect=n={th}dB:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return list(zip(st, en))

def split_take(w, n, texts, work, key):
    D = dur(w); sil = silences(w)
    lead = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    tail = sil[-1][0] if sil and sil[-1][1] > D - 0.05 else D
    inner = [s for s in sil if s[0] > lead + 0.05 and s[1] < tail - 0.05]
    if n > 1 and len(inner) >= n - 1:
        # choose n-1 pauses: long pauses preferred, near the positions expected from the characters of each line
        tot = sum(len(t) for t in texts); acc = 0; exp = []
        for t in texts[:-1]:
            acc += len(t); exp.append(lead + (tail - lead) * acc / tot)
        unit = (tail - lead) / n
        M = len(inner); INF = 1e18
        def cost(k, j):
            m = (inner[j][0] + inner[j][1]) / 2; g = inner[j][1] - inner[j][0]
            return ((m - exp[k]) / unit) ** 2 - 3.0 * min(g, 1.5)
        dp = [[INF] * M for _ in range(n - 1)]; bk = [[-1] * M for _ in range(n - 1)]
        for j in range(M): dp[0][j] = cost(0, j)
        for k in range(1, n - 1):
            best, bj = INF, -1
            for j in range(M):
                if j - 1 >= 0 and dp[k - 1][j - 1] < best: best, bj = dp[k - 1][j - 1], j - 1
                if best < INF: dp[k][j] = best + cost(k, j); bk[k][j] = bj
        j = min(range(M), key=lambda x: dp[n - 2][x]); pick = []
        for k in range(n - 2, -1, -1): pick.append(j); j = bk[k][j]
        cuts = [inner[x] for x in sorted(pick)]
    elif n > 1:  # fallback: proportional by characters
        tot = sum(len(t) for t in texts); acc = 0; cuts = []
        for t in texts[:-1]:
            acc += len(t); x = lead + (tail - lead) * acc / tot; cuts.append((x, x))
    else:
        cuts = []
    bounds = [lead] + [c for s in cuts for c in s] + [tail]
    out = []
    for i in range(n):
        a, b = bounds[2 * i], bounds[2 * i + 1]
        a = max(0, a - 0.04); b = min(D, b + 0.08)
        o = os.path.join(work, f"{key}_{i}.wav")
        sh("ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", w, "-af",
           "silenceremove=stop_periods=-1:stop_duration=0.45:stop_threshold=-40dB:stop_silence=0.3,aresample=44100",
           "-ac", "1", o)
        out.append(o)
    return out

def main():
    plan_p, part, vdir, rdir, out, hook = sys.argv[1:7]
    spec = importlib.util.spec_from_file_location("plan", plan_p); plan = importlib.util.module_from_spec(spec); spec.loader.exec_module(plan)
    segs = getattr(plan, part)
    work = os.path.join(os.path.dirname(os.path.abspath(out)), f"_dub_{part}"); os.makedirs(work, exist_ok=True)
    T = 0.0; cues = []; vparts = []; aparts = []; report = []
    for s in segs:
        raw = os.path.join(rdir, s["file"] + ".mkv")
        A, L = [int(x) for x in s["file"].split("_")[1:3]]
        r0 = A - (dur(raw) - L)
        a, b = s["a"], s["b"]; base = b - a
        placed = []  # (start_rel, wavpath, d, text)
        if s["type"] == "narr":
            w = os.path.join(vdir, f"{s['id']}_K.wav")
            c = split_take(w, 1, [s["text"]], work, s["id"])[0]; d = dur(c)
            placed.append((0.35, c, d, s["text"])); need = 0.35 + d + 0.7
            if need <= base: base = need; slow = 1.0
            else: slow = min(1.4, need / base)
            seglen = need
        else:
            chunks = {}
            for v in sorted(set(l[1] for l in s["lines"])):
                ls = [l for l in s["lines"] if l[1] == v]
                cs = split_take(os.path.join(vdir, f"{s['id']}_{v}.wav"), len(ls), [l[2] for l in ls], work, f"{s['id']}_{v}")
                for l, c in zip(ls, cs): chunks[(l[0], v)] = c
            lines = sorted(s["lines"], key=lambda l: l[0])
            slow = 1.0
            for attempt in range(2):
                placed = []; cur = 0.0
                for k, (t, v, txt) in enumerate(lines):
                    c = chunks[(t, v)]; d = dur(c); st = max((t - a) * slow, cur + 0.08)
                    nxt = (lines[k + 1][0] - a) * slow if k + 1 < len(lines) else None
                    f = 1.0
                    if nxt is not None and st + d > nxt and d > 0.6:
                        f = min(1.2, d / max(0.5, nxt - st))
                    if f > 1.01:
                        c2 = c.replace(".wav", "_f.wav"); sh("ffmpeg", "-v", "error", "-y", "-i", c, "-af", f"atempo={f:.3f}", c2); c = c2; d = dur(c)
                    placed.append((st, c, d, txt)); cur = st + d
                need = cur + 0.5
                if need <= base * slow + 0.05: break
                slow = min(1.2, need / base)
            seglen = max(base * slow, need)
        # video
        v = os.path.join(work, f"{s['id']}.mp4")
        vf = (f"setpts={slow:.4f}*(PTS-STARTPTS),fps=25,scale=1376:-2,crop=1280:ih-ih/15,pad=1280:720:0:(oh-ih)/2,eq=gamma=1.15:saturation=1.05,"
              f"tpad=stop_mode=clone:stop_duration=6,trim=duration={seglen:.3f},setpts=PTS-STARTPTS,format=yuv420p")
        sh("ffmpeg", "-v", "error", "-y", "-ss", f"{a - r0:.3f}", "-t", f"{base + 0.2:.3f}", "-i", raw, "-an", "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", v)
        seglen = dur(v)
        # audio
        aw = os.path.join(work, f"{s['id']}.wav")
        ins = []; flt = []
        for i, (st, c, d, txt) in enumerate(placed):
            ins += ["-i", c]; flt.append(f"[{i}]adelay={int(st * 1000)}:all=1[x{i}]")
        mix = ";".join(flt) + ";" + "".join(f"[x{i}]" for i in range(len(placed))) + \
              f"amix=inputs={len(placed)}:normalize=0,apad=whole_dur={seglen:.3f},atrim=0:{seglen:.3f}[o]"
        sh("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", mix, "-map", "[o]", "-ar", "44100", "-ac", "1", aw)
        # captions
        for i, (st, c, d, txt) in enumerate(placed):
            if s["type"] == "narr":
                sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", txt) if x.strip()]
                n = sum(len(x) for x in sents); q = st
                for x in sents:
                    e = q + d * len(x) / n; cues.append((T + q, T + e - 0.05, x)); q = e
            else:
                e = st + d + 0.25
                if i + 1 < len(placed): e = min(e, placed[i + 1][0] - 0.02)
                cues.append((T + st, T + max(e, st + 0.6), txt))
        report.append({"id": s["id"], "type": s["type"], "src": [a, b], "len": round(seglen, 2), "slow": round(slow, 3)})
        vparts.append(v); aparts.append(aw); T += seglen
    lst = os.path.join(work, "v.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in vparts))
    alst = os.path.join(work, "a.txt"); open(alst, "w").write("".join(f"file '{p}'\n" for p in aparts))
    basev = os.path.join(work, "base.mp4"); basea = os.path.join(work, "base.wav")
    sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", basev)
    sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", alst, "-c", "copy", basea)
    total = dur(basev)
    ass = os.path.join(work, "caps.ass"); ass_file(ass, hook, cues, total, landscape=True)
    sh("ffmpeg", "-v", "error", "-y", "-i", basev, "-i", basea, "-filter_complex",
       f"[0:v]ass={ass}:fontsdir={FONTS}[v];[1:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]", "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "medium", "-b:v", "1100k", "-maxrate", "1600k", "-bufsize", "3200k",
       "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", out)
    json.dump({"segments": report, "duration": round(total, 2)}, open(out + ".json", "w"), indent=1)
    print(json.dumps({"duration": round(total, 2), "segments": report}))

if __name__ == "__main__":
    main()
