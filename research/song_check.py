"""Songs the music list misses: a script ♪ block whose detected stretch doesn't cover most of the song."""
import json, os, sys
sys.path.insert(0, r"D:\Tools\BraviaDebloat\amv-app\research")
from music_timings import lines, blocks
H = r"D:\Tools\BraviaDebloat\amv-app\research"
sound = json.load(open(os.path.join(H, "..", "assets", "sound.json"), encoding="utf-8"))
from make_sound import app_id
bad = []; total = 0
for f in sorted(os.listdir(os.path.join(H, "music2"))):
    name = f[:-5]; L = lines(os.path.join(H, "fixed", name + ".txt"))
    if not os.path.exists(os.path.join(H, "fixed", name + ".txt")): continue
    m = sound.get(app_id(name), {}).get("m") or []
    for b, a_, lyr in blocks(L):
        if not lyr: continue
        total += 1
        t0 = L[lyr[0]][0]; t1 = L[a_][0] if a_ is not None else t0 + 60
        span = max(1, t1 - t0)
        cov = sum(max(0, min(z, t1) - max(a, t0)) for a, z, *_ in m)
        skip = sum(max(0, min(r[3], t1) - max(r[2], t0)) for r in m if r[2] >= 0)
        if cov < 0.5 * span: bad.append((name, t0, t1, round(cov), round(skip)))
print(f"{len(bad)} of {total} songs not covered: (episode, song start, narration back, covered s, skippable s)")
for x in bad: print(" ", x)
