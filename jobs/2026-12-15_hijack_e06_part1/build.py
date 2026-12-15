import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sections as S
SRC = "Hijack.S01.1080p.WEBRip.x265[eztv.re]/Hijack.S01E06.1080p.WEBRip.x265[eztv.re].mp4"
def raw(t):
    if t % 4 == 0 and t < 1020: return 'a', t
    if (t - 1011) % 4 == 0 and t < 2032: return 'b', t - 1011
    return 'c', t - 2032
jobs = []; shots = []
for k, (P, X) in enumerate(((S.P1, S.X1), (S.P2, S.X2)), 1):
    secs = []
    for i, (clips, lines) in enumerate(P):
        lines = list(lines)
        if i in X:
            if i == len(P) - 1: lines.insert(len(lines) - 1, X[i])
            else: lines.append(X[i])
        secs.append({"clips": [f"t_{c:04d}.mp4" for c in clips], "lines": lines, "voice_key": f"p{k}s{i}"})
        jobs.append([f"p{k}s{i}", "K", " ".join(lines)])
        for c in clips: shots.append((c,) + raw(c))
    d = f"2026-12-15_hijack_e06_part{k}"
    cfg = {"id": d, "type": "post", "status": "awaiting_voice", "show": "Hijack S01E06", "part": k, "source": SRC,
           "tts": "aistudio", "voice": "Kore", "hook": f"හයිජැක් 6 කොටස - {k} කොටස",
           "segments": [[c, c + 4] for c, _ in P for c in c] if False else [[c, c + 4] for cl, _ in P for c in cl],
           "sections": secs}
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "script.json")
    if os.path.exists(p):
        old = json.load(open(p, encoding='utf-8')); old.update({kk: cfg[kk] for kk in ("sections", "segments", "hook")}); cfg = old
    json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(jobs, open("2026-12-15_hijack_e06_part1/tts_jobs.json", "w", encoding="utf-8"), ensure_ascii=False)
open("/home/claude/w6/shots.txt", "w").write("\n".join(f"{t} {f} {r}" for t, f, r in shots))
print(len(jobs), len(shots))
