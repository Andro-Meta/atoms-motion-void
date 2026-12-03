"""Suggest artist and title for each song stretch, by asking Shazam (shazamio: unofficial, free, no key; a one-off run).
Suggestions only: research/songs/ids/<show>.json, for the song marker; Michael's marks are never changed here.
For each stretch (his marks if saved, else the ones found in music2/), up to three 15 s pieces are sent; a song
found by more than one piece is the safer suggestion. (AcoustID was tried first: it matches whole files, not
clips with talk over them, and found 0 of 10 stretches where Shazam found Piaf at once.)
usage: python research/identify_songs.py <folder with the episode mp3s> [show...]   (no shows = every transcript)"""
import asyncio, glob, json, os, subprocess, sys, tempfile
from music_timings import audio_for, HERE

OUT = os.path.join(HERE, "songs", "ids")
PIECE = 15
GAP = 1.5   # ponytail: seconds between requests, to stay polite to an unofficial endpoint; raise if Shazam starts refusing


def stretches(show):
    mp = os.path.join(HERE, "songs", show + ".json")
    if os.path.exists(mp): return [(m["start"], m["end"]) for m in json.load(open(mp, encoding="utf-8"))["marks"] if m.get("kind") not in ("clip", "ad")]
    mf = os.path.join(HERE, "music2", show + ".json")
    out = []
    for b in (json.load(open(mf, encoding="utf-8")) if os.path.exists(mf) else []):
        a, z = b.get("music_start") or b.get("lyrics_start"), b.get("music_end") or b.get("lyrics_end")
        if a is not None and z is not None and z - a >= 10: out.append((a, z))
    return out


def pieces(a, z):
    """Up to three 15 s starts spread over the stretch (one if it's short)."""
    if z - a <= PIECE * 2: return [round(a + 1, 1)]
    return sorted({round(a + f * (z - a - PIECE), 1) for f in (0.1, 0.5, 0.9)})


def found(r):
    """Shazam's answer -> {artist, title, album, shazam, apple} or None."""
    t = r.get("track")
    if not t: return None
    meta = {m.get("title"): m.get("text") for s in t.get("sections", []) for m in s.get("metadata", []) or []}
    apple = next((o.get("actions", [{}])[0].get("uri") for o in (t.get("hub", {}).get("options") or []) if o.get("actions")), None)
    return {"artist": t.get("subtitle"), "title": t.get("title"), "album": meta.get("Album"), "shazam": t.get("url"),
            "apple": apple if apple and apple.startswith("http") else None}


async def run(folder, shows):
    from shazamio import Shazam
    sz = Shazam()
    os.makedirs(OUT, exist_ok=True)
    for show in shows:
        mp3 = audio_for(folder, show)
        if not mp3: print(show, "no audio", flush=True); continue
        res = []
        for a, z in stretches(show):
            hits = {}
            for at in pieces(a, z):
                with tempfile.TemporaryDirectory() as d:
                    f = os.path.join(d, "p.ogg")
                    subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(at), "-t", str(PIECE), "-i", mp3, "-vn", f], check=True)
                    try: h = found(await sz.recognize(f))
                    except Exception as e: print("  shazam error at %s %.0f: %s" % (show, at, e), flush=True); h = None
                await asyncio.sleep(GAP)
                if h:
                    k = (h["artist"], h["title"]); hits.setdefault(k, dict(h, pieces=0, at=[]))
                    hits[k]["pieces"] += 1; hits[k]["at"].append(at)
            ranked = sorted(hits.values(), key=lambda h: -h["pieces"])
            res.append({"start": a, "end": z, "tried": len(pieces(a, z)), "suggest": ranked})
            top = ranked[0] if ranked else None
            print("  %7.1f-%7.1f  %s" % (a, z, "%s - %s (%d/%d)" % (top["artist"], top["title"], top["pieces"], len(pieces(a, z))) if top else "no match"), flush=True)
        json.dump(res, open(os.path.join(OUT, show + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(show, "%d of %d stretches matched" % (sum(1 for r in res if r["suggest"]), len(res)), flush=True)


if __name__ == "__main__":
    assert pieces(0, 20) == [1.0] and len(pieces(0, 300)) == 3 and pieces(0, 300)[0] == 28.5
    assert found({}) is None and found({"track": {"subtitle": "A", "title": "T", "url": "u"}})["artist"] == "A"
    shows = sys.argv[2:] or sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(HERE, "fixed", "*.txt")))
    asyncio.run(run(sys.argv[1], shows))
