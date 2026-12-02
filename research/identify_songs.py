"""Suggest artist and title for each song stretch, by audio fingerprint (Chromaprint fpcalc + AcoustID / MusicBrainz).
Suggestions only: research/songs/ids/<show>.json, shown in the song marker; Michael's marks are never changed here.
For each stretch (his marks if saved, else the ones found in music2/), three 30 s pieces are fingerprinted and looked up;
a recording found by more than one piece, or with a high score, is the suggestion.
Needs: the AcoustID application key in %USERPROFILE%\\.acoustid_key (set_acoustid_key.ps1), fpcalc (tools/fpcalc).
usage: python research/identify_songs.py <folder with the episode mp3s> <show> [show...]"""
import json, os, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from music_timings import audio_for, HERE

FPCALC = next((os.path.join(r, f) for r, _, fs in os.walk(os.path.join(HERE, "..", "..", "tools", "fpcalc")) for f in fs if f == "fpcalc.exe"), "fpcalc")
OUT = os.path.join(HERE, "songs", "ids")
PIECE = 30


def stretches(show):
    mp = os.path.join(HERE, "songs", show + ".json")
    if os.path.exists(mp): return [(m["start"], m["end"]) for m in json.load(open(mp, encoding="utf-8"))["marks"]]
    mf = os.path.join(HERE, "music2", show + ".json")
    out = []
    for b in (json.load(open(mf, encoding="utf-8")) if os.path.exists(mf) else []):
        a, z = b.get("music_start") or b.get("lyrics_start"), b.get("music_end") or b.get("lyrics_end")
        if a is not None and z is not None and z - a >= 10: out.append((a, z))
    return out


def pieces(a, z):
    """Up to three 30 s pieces spread over the stretch (one, shorter, if it's short)."""
    if z - a <= PIECE + 4: return [(a + 1, max(8, z - a - 2))]
    return sorted({(round(a + f * (z - a - PIECE), 1), PIECE) for f in (0.1, 0.5, 0.9)})


def fingerprint(mp3, at, dur):
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "p.wav")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(at), "-t", str(dur), "-i", mp3, "-ac", "2", "-ar", "44100", wav], check=True)
        r = json.loads(subprocess.run([FPCALC, "-json", wav], capture_output=True, text=True, check=True).stdout)
    return r["fingerprint"], int(r["duration"])


def lookup(key, fp, dur):
    body = urllib.parse.urlencode({"client": key, "duration": dur, "fingerprint": fp, "meta": "recordings releasegroups compress", "format": "json"}).encode()
    for tries in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request("https://api.acoustid.org/v2/lookup", data=body, headers={"User-Agent": "amv-song-id/1"}), timeout=30) as r:
                d = json.load(r)
            if d.get("status") == "ok": return d.get("results", [])
            raise RuntimeError(d.get("error", {}).get("message", "lookup failed"))
        except urllib.error.HTTPError as e:   # a refused lookup (bad key, bad request) is an error, not "no match"
            msg = json.loads(e.read() or b"{}").get("error", {}).get("message", str(e))
            if e.code < 500: raise SystemExit("AcoustID refused the lookup: " + msg)
            time.sleep(2 + tries * 3)
        except OSError:
            time.sleep(2 + tries * 3)
    raise SystemExit("AcoustID didn't answer after 3 tries")


def best(results):
    """[(score, artist, title, album)] for each recording found."""
    out = []
    for r in results:
        for rec in r.get("recordings", []) or []:
            if not rec.get("title"): continue
            artist = " & ".join(a["name"] for a in rec.get("artists", []))
            album = next((g.get("title") for g in rec.get("releasegroups", []) or []), None)
            out.append((round(r["score"], 3), artist, rec["title"], album))
    return out


def main(folder, shows):
    key = open(os.path.join(os.environ["USERPROFILE"], ".acoustid_key"), encoding="utf-8").read().strip()
    os.makedirs(OUT, exist_ok=True)
    for show in shows:
        mp3 = audio_for(folder, show)
        if not mp3: print(show, "no audio"); continue
        found = []
        for a, z in stretches(show):
            hits = {}
            for at, dur in pieces(a, z):
                fp, d = fingerprint(mp3, at, dur); time.sleep(0.4)   # AcoustID asks for at most 3 requests a second
                for sc, artist, title, album in best(lookup(key, fp, d)):
                    h = hits.setdefault((artist, title), {"artist": artist, "title": title, "album": album, "score": 0, "pieces": 0})
                    h["score"] = max(h["score"], sc); h["pieces"] += 1
            ranked = sorted(hits.values(), key=lambda h: (-h["pieces"], -h["score"]))[:3]
            found.append({"start": a, "end": z, "suggest": ranked})
            top = ranked[0] if ranked else None
            print("  %7.1f-%7.1f  %s" % (a, z, "%s - %s (%d/%d pieces, score %.2f)" % (top["artist"], top["title"], top["pieces"], len(pieces(a, z)), top["score"]) if top else "no match"), flush=True)
        json.dump(found, open(os.path.join(OUT, show + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(show, "%d of %d stretches matched" % (sum(1 for f in found if f["suggest"]), len(found)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
