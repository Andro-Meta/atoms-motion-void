"""Test spots for the Sound feature -> assets/soundtest.json (the app's Sound > Test it list).
  loud: the 10 music stretches that peaked highest over Sherwin's voice (hear them turned down)
  skip: 10 skips (the longest, and ones where the script cap moved the end), started 8 s before the jump
  who:  the 13 sung songs whose singer match was close to the cut (is it Sherwin?)
usage: python research/make_soundtest.py   (after make_sound.py and whose_song.py)"""
import json, os
from make_sound import HERE, app_id

def mmss(t): return "%d:%02d" % (int(t) // 60, int(t) % 60)

def main():
    full = json.load(open(os.path.join(HERE, "sound_full.json"), encoding="utf-8"))
    titles = {e["id"]: ("AMV %s: " % e["id"][4:] if e["id"][4:].isdigit() else "") + e["title"] for e in json.load(open(os.path.join(HERE, "..", "assets", "episodes.json"), encoding="utf-8"))["episodes"]}
    W = json.load(open(os.path.join(HERE, "whose_song.json"), encoding="utf-8"))
    raw = {n: json.load(open(os.path.join(HERE, "music2", n + ".json"), encoding="utf-8")) for n in full}
    rows = [(n, o) for n, e in full.items() for o in e["music"]]
    out = []
    for n, o in sorted(rows, key=lambda r: -r[1]["down"])[:10]:
        out.append({"kind": "loud", "ep": app_id(n), "at": max(0, o["a"] - 8),
                    "title": "%s %s" % (titles.get(app_id(n), n), mmss(o["a"])), "note": "was %.0f dB over his voice; now turned down" % o["down"]})
    sk = [(n, o) for n, o in rows if o["skip"]]
    longest = sorted(sk, key=lambda r: r[1]["skip"][0] - r[1]["skip"][1])[:5]
    capped = [(n, o) for n, o in sk if any(r["skip"] and abs(r["skip"][1] - o["skip"][1]) > 1 and abs(r["skip"][0] - o["skip"][0]) < 1 for r in raw[n])][:5]
    for n, o in longest + capped:
        out.append({"kind": "skip", "ep": app_id(n), "at": max(0, o["skip"][0] - 8),
                    "title": "%s %s" % (titles.get(app_id(n), n), mmss(o["skip"][0])), "note": "jumps %s → %s" % (mmss(o["skip"][0]), mmss(o["skip"][1]))})
    thr = W["threshold"]
    for s in sorted((s for s in W["songs"] if s["known"] is None and abs(s["sim"] - thr) < 0.08 and "why" not in s), key=lambda s: s["ep"]):   # "why": settled by lyrics/credits
        r = raw[s["ep"]][s["block"]]
        out.append({"kind": "who", "ep": app_id(s["ep"]), "at": max(0, (r["lyrics_start"] or r["script_times"][0] or 0) - 2), "block": s["block"],
                    "title": "%s %s" % (titles.get(app_id(s["ep"]), s["ep"]), mmss(r["lyrics_start"] or 0)),
                    "note": "match %.2f (cut %.2f): currently counted as %s" % (s["sim"], thr, "Sherwin" if s["sherwin"] else "not Sherwin")})
    json.dump(out, open(os.path.join(HERE, "..", "assets", "soundtest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print({k: sum(1 for x in out if x["kind"] == k) for k in ("loud", "skip", "who")})

if __name__ == "__main__":
    assert mmss(95) == "1:35"
    main()
