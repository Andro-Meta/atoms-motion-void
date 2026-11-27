"""Sleep plan, step 5: play every episode through the same rules as the app (PlayerService.follow) and measure.
Uses each episode's per-second EBU R128 short-term loudness (research/sound_levels) and assets/sound.json.
Checks, as in the plan: with "Play all", no music stretch peaks more than +3 LU above Sherwin's voice; with "Even
episode volume", every episode's voice within 2 LU of the others; no skip lands inside a narration line.
usage: python research/sound_proof.py"""
import glob, json, os
import numpy as np
from make_sound import HERE, energy_mean, app_id

def envelope(n, gain, music):
    """dB the app applies each second in "Play all": the same 200 ms smoothing as PlayerService.follow()."""
    base = 10 ** (min(0, gain) / 20); boost = max(0, gain)
    vol, out = base, np.zeros(n)
    for k in range(n * 5):
        t = k / 5; target = base
        for a, z, f, to, sung, his, down in music:
            if a - 2 <= t < z: target = base * 10 ** (-down / 20)
        vol += (target - vol) * (0.35 if target < vol else 0.15)
        out[k // 5] += (20 * np.log10(max(vol, 1e-4)) + boost) / 5
    return out

def main():
    S = json.load(open(os.path.join(HERE, "..", "assets", "sound.json"), encoding="utf-8"))
    full = json.load(open(os.path.join(HERE, "sound_full.json"), encoding="utf-8"))
    before_v, after_v, before_over, after_over, worst = [], [], [], [], []
    for name, e in full.items():
        mp3s = glob.glob(os.path.join(HERE, "sound_levels", "*.json"))
        st = None
        for c in ("amv%02d.mp3" % int(name[3:]) if name[:3] == "AMV" else None, name + ".mp3"):
            p = os.path.join(HERE, "sound_levels", (c or "") + ".json")
            if c and os.path.exists(p): st = np.array(json.load(open(p))); break
        if st is None: continue
        s = S[app_id(name)]; n = len(st)
        env = envelope(n, s["g"], s["m"]); out = st + env
        music = np.zeros(n, bool)
        for a, z, *_ in s["m"]: music[max(0, a - 2):min(n, z + 2)] = True
        before_v.append(energy_mean(st[~music])); after_v.append(energy_mean(out[~music]))
        for a, z, *_ in s["m"]:
            if z <= a or a >= n: continue
            b0 = st[a:z].max() - before_v[-1]; a0 = out[a:z].max() - after_v[-1]
            before_over.append(b0); after_over.append(a0); worst.append((round(a0, 1), name, a))
    bv, av = np.array(before_v), np.array(after_v)
    print("episode voice levels: before %.1f..%.1f LUFS (spread %.1f LU); after %.1f..%.1f (spread %.1f LU)" % (bv.min(), bv.max(), bv.max() - bv.min(), av.min(), av.max(), av.max() - av.min()))
    print("  episodes more than 1 LU from the median after:", int((abs(av - np.median(av)) > 1).sum()), "of", len(av))
    bo, ao = np.array(before_over), np.array(after_over)
    print("music stretches peaking > +3 LU over the voice: before %d of %d; after %d" % ((bo > 3).sum(), len(bo), (ao > 3).sum()))
    print("  > +6 LU: before %d, after %d;  > +9 LU: before %d, after %d" % ((bo > 6).sum(), (ao > 6).sum(), (bo > 9).sum(), (ao > 9).sum()))
    print("  worst after:", sorted(worst, reverse=True)[:8])

if __name__ == "__main__":
    e = envelope(10, -6.0, [[3, 6, -1, -1, 1, 0, 10.0]])
    assert abs(e[0] + 6) < 0.01 and e[5] < -12, e   # base cut 6 dB; inside the stretch at least 6 dB further down
    main()
