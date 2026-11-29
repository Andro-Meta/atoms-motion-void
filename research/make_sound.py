"""Sleep plan, step 3: the per-episode sound file the player follows -> assets/sound.json
For every episode: the gain that brings Sherwin's voice to the same level as every other episode, and each music
stretch with where it starts and ends, where a skip jumps from and to, whether it is sung, whether Sherwin sings it,
and how far to turn it down so its loudest moment is no louder than his voice.
Inputs: research/music2/*.json (timings), research/whose_song.json (singer), the episode mp3s (loudness, measured here
with ffmpeg's EBU R128 meter and cached in research/sound_levels/).
usage: python research/make_sound.py <folder with the episode mp3s>"""
import glob, json, os, re, subprocess, sys
import numpy as np
from music_timings import lines, blocks, audio_for, HERE, WPS

TARGET = -18.0        # LUFS every episode's voice is brought to ("even episode volume")
MAX_GAIN = 10.0       # dB, either way

def short_term(mp3):
    """EBU R128 short-term loudness (3 s window), one value per second, cached."""
    os.makedirs(os.path.join(HERE, "sound_levels"), exist_ok=True)
    cache = os.path.join(HERE, "sound_levels", os.path.basename(mp3) + ".json")
    if os.path.exists(cache): return np.array(json.load(open(cache)))
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", mp3, "-af", "ebur128=framelog=info", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace").stderr
    vals = {}
    for m in re.finditer(r"t:\s*([\d.]+)\s+TARGET.*?S:\s*(-?[\d.]+|-inf)", r):
        vals[int(float(m.group(1)))] = float(m.group(2)) if m.group(2) != "-inf" else -70.0
    st = [vals.get(i, -70.0) for i in range(max(vals) + 1 if vals else 0)]
    json.dump(st, open(cache, "w")); return np.array(st)

def cached_audio(folder, name):
    """The mp3's name when only its cached loudness is still here (the episode files aren't kept)"""
    m = re.match(r"AMV0?(\d+)$", name)
    for c in ([f"amv{int(m.group(1)):02d}.mp3"] if m else []) + [name + ".mp3"]:
        if os.path.exists(os.path.join(HERE, "sound_levels", c + ".json")): return os.path.join(folder, c)
    raise FileNotFoundError(name + ": no mp3 and no cached loudness")

def energy_mean(db):
    db = np.asarray(db); db = db[db > -60]
    return float(10 * np.log10(np.mean(10 ** (db / 10)))) if len(db) else -70.0

def app_id(name):
    m = re.match(r"(?:AMV|amv_)0?(\d+)$", name)
    return "amv:%d" % int(m.group(1)) if m else "amv:" + name[4:]

def capped_skip(r, b, a_, L):
    """The stretch's skip, never starting before the line before is said nor ending later than 1 s before the next line."""
    if not r["skip"]: return None
    s0, s1 = r["skip"]
    if b is not None: s0 = max(s0, L[b][0] + len(L[b][1].split()) / WPS)
    if a_ is not None: s1 = min(s1, L[a_][0] - 1)
    return [round(s0, 1), round(s1, 1)] if s1 - s0 >= 4 else None

def episode(name, folder, who):
    L = lines(os.path.join(HERE, "fixed", name + ".txt")); B = blocks(L)
    R = json.load(open(os.path.join(HERE, "music2", name + ".json"), encoding="utf-8"))
    st = short_term(audio_for(folder, name) or cached_audio(folder, name)); n = len(st)
    music = np.zeros(n, bool); out = []
    for i, ((b, a_, lyr), r) in enumerate(zip(B, R)):
        a = next((x for x in (r["music_start"], r["narration_end"], r["script_times"][0]) if x is not None), 0)
        z = next((x for x in (r["music_end"], r["narration_resume"], r["script_times"][1]) if x is not None), a + 8)
        if lyr and a_ is not None:   # a song the script marks (its lines start with a note) that the detector caught only part of:
            t0, t1 = L[lyr[0]][0], L[a_][0]   # trust the script, from its first sung line to the next spoken one (AMV 19 at 25:52 was missed)
            if max(0, min(z, t1) - max(a, t0)) < 0.5 * (t1 - t0):
                a, z = min(a, t0), t1
                r = dict(r, skip=[min(r["skip"][0], t0 - 0.5) if r.get("skip") else t0 - 0.5, t1 - 1], script=True)   # any music before it still skipped
        a, z = int(a), int(np.ceil(z))
        if z <= a: continue
        music[max(0, a - 2):min(n, z + 2)] = True
        out.append({"a": a, "z": z, "skip": capped_skip(r, b, a_, L), "sung": r["sung"],
                    "sherwin": bool(who.get((name, i), False)), "script": r.get("script", False), "peak": float(st[a:z].max()) if z > a and a < n else -70.0})
    voice = energy_mean(st[~music])            # Sherwin's voice: everything that isn't music
    for o in out: o["down"] = round(max(0.0, o["peak"] - voice), 1)
    return {"voice": round(voice, 1), "gain": round(float(np.clip(TARGET - voice, -MAX_GAIN, MAX_GAIN)), 1), "music": out}

def main(folder):
    W = json.load(open(os.path.join(HERE, "whose_song.json"), encoding="utf-8"))["songs"]
    who = {(o["ep"], o["block"]): o["sherwin"] for o in W}
    res, full = {}, {}
    ep_path = os.path.join(HERE, "skip_edges.json")   # skip edges set from the heard words (skip_edges.py), when available
    edges = json.load(open(ep_path, encoding="utf-8")) if os.path.exists(ep_path) else {}
    for f in sorted(glob.glob(os.path.join(HERE, "music2", "*.json"))):
        name = os.path.basename(f)[:-5]
        e = episode(name, folder, who); full[name] = e
        for o in e["music"]:
            ed = edges.get(app_id(name), {})
            if o["skip"] and str(o["skip"][0]) in ed: o["skip"] = [ed[str(o["skip"][0])][0], o["skip"][1]] if o["script"] else ed[str(o["skip"][0])]   # a script-led song keeps its end
        # compact for the app: [start, end, skipFrom, skipTo, sung, sherwin, turnDownDb]  (skip -1,-1 = none)
        res[app_id(name)] = {"g": e["gain"], "m": [[o["a"], o["z"], *(o["skip"] or [-1, -1]), int(o["sung"]), int(o["sherwin"]), o["down"]] for o in e["music"]]}
        print(name, "voice", e["voice"], "gain", e["gain"], "stretches", len(e["music"]), flush=True)
    xp = os.path.join(HERE, "sound_extra.json")   # shows measured by hand (Unputdownable: word-timed edges of its opening and closing music)
    if os.path.exists(xp): res.update(json.load(open(xp, encoding="utf-8")))
    json.dump(full, open(os.path.join(HERE, "sound_full.json"), "w", encoding="utf-8"), indent=1)
    json.dump(res, open(os.path.join(HERE, "..", "assets", "sound.json"), "w", encoding="utf-8"), separators=(",", ":"))
    print("assets/sound.json:", len(res), "episodes,", sum(len(v["m"]) for v in res.values()), "stretches")

if __name__ == "__main__":
    assert app_id("AMV09") == "amv:9" and app_id("amv_30") == "amv:30" and app_id("amv_oldnumber8") == "amv:oldnumber8"
    L = [(0, "one two three four five six"), (100, "next line")]
    assert capped_skip({"skip": [1.0, 99.5]}, 0, 1, L) == [2.3, 99.0]
    assert capped_skip({"skip": [1.0, 4.0]}, 0, 1, L) is None
    main(sys.argv[1])
