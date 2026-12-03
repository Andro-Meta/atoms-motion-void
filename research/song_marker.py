"""Song marker: a little local app for dialling in where each song starts and ends.
Opens each show beside a ruler in seconds (waveform, spoken-word ticks, the script), with the songs already found
(research/music2, the script's lyric paragraphs) as start/end markers to drag, nudge, add and tick off. Marks save to
research/songs/<show>.json; make_scripts.py uses them for the read-along's song timing.
usage: python research/song_marker.py <folder with the episode mp3s> [port]      then open http://127.0.0.1:8781"""
import json, os, re, subprocess, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import numpy as np
from music_timings import audio_for, HERE
from make_scripts import name_for

APP = os.path.join(HERE, "..")
OUT = os.path.join(HERE, "songs"); os.makedirs(os.path.join(OUT, "env"), exist_ok=True)
BIN = 0.002   # waveform: one peak per 2 ms
FOLDER = sys.argv[1] if len(sys.argv) > 1 else "."
SAFE = re.compile(r"^[A-Za-z0-9_]+$")


def shows():
    """[(transcript name, script name, episode)] for every show with audio here."""
    eps = json.load(open(os.path.join(APP, "assets", "episodes.json"), encoding="utf-8"))
    eps = {e["id"]: e for e in (eps["episodes"] if isinstance(eps, dict) else eps)}
    out = []
    for f in sorted(os.listdir(os.path.join(HERE, "fixed"))):
        if not f.endswith(".txt"): continue
        t = f[:-4]
        if not audio_for(FOLDER, t): continue
        s = name_for(f); e = eps.get(s.replace("amv_", "amv:", 1)) or {}
        out.append((t, s, e))
    return out


def auto_marks(t, s, paras):
    """The songs already found: music blocks with music in them (music_timings2), and lyric paragraphs not inside one."""
    marks = []
    mf = os.path.join(HERE, "music2", t + ".json")
    for b in (json.load(open(mf, encoding="utf-8")) if os.path.exists(mf) else []):
        a = b.get("music_start") or b.get("lyrics_start"); z = b.get("music_end") or b.get("lyrics_end")
        if a is None or z is None or z - a < 3: continue
        lp = next((p for p in paras if p["song"] and p["start"] is not None and a - 20 <= p["start"] <= z + 5), None)
        if lp: a, z = min(a, lp["start"]), max(z, lp["end"] or z)   # the music and its sung words, whichever reaches further
        marks.append({"start": round(a, 3), "end": round(z, 3), "label": (lp["text"][:60] if lp else "Instrumental"), "checked": False})
    for p in paras:
        if p["song"] and p["start"] is not None and not any(m["start"] - 5 <= p["start"] <= m["end"] + 5 for m in marks):
            marks.append({"start": p["start"], "end": p["end"], "label": p["text"][:60], "checked": False})
    merged = []   # two lyric paragraphs can match one piece of music: overlapping songs become one
    for m in sorted(marks, key=lambda m: m["start"]):
        if merged and m["start"] <= merged[-1]["end"]: merged[-1]["end"] = max(merged[-1]["end"], m["end"])
        else: merged.append(m)
    return merged


def show_data(t):
    s = next((x for x in shows() if x[0] == t), None)
    if not s: return None
    _, name, ep = s
    txt = [l.rstrip("\n").split("\t", 1) for l in open(os.path.join(APP, "assets", "scripts", name + ".txt"), encoding="utf-8") if "\t" in l]
    sp = os.path.join(APP, "assets", "scripts", name + ".sync")
    sync = [list(map(int, l.split("\t"))) for l in open(sp) if "\t" in l] if os.path.exists(sp) else []
    paras = []
    for i, (sec, text) in enumerate(txt):
        a, z = (sync[i] if i < len(sync) and sync[i][0] >= 0 else (None, None))
        paras.append({"t": int(sec), "start": a / 1000 if a is not None else None, "end": z / 1000 if z is not None else None, "text": text, "song": text.startswith("♪"), "key": text[:40]})
    wf = os.path.join(HERE, "words", t + ".json")
    words = [[w[0], w[1]] for w in json.load(open(wf, encoding="utf-8"))] if os.path.exists(wf) else []
    mp = os.path.join(OUT, t + ".json")
    saved = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else None
    for fx in (saved or {}).get("paras", []):   # spoken paragraphs Michael dragged to where they're said (make_scripts.py moved(): same match)
        ix = [i for i, p in enumerate(paras) if p["key"] == fx["key"] and not p["song"]]
        if ix: paras[min(ix, key=lambda i: abs((paras[i]["start"] if paras[i]["start"] is not None else paras[i]["t"]) - fx["start"]))]["moved"] = fx["start"]
    for p in paras: p["orig"] = p["text"]
    used = set()
    for e in (saved or {}).get("edits", []):   # Michael's script fixes (make_scripts.py edited(): same match)
        ix = [i for i, p in enumerate(paras) if p["key"] == e["key"] and i not in used]
        if not ix: continue
        i = min(ix, key=lambda i: abs(paras[i]["t"] - e.get("at", paras[i]["t"]))); used.add(i)
        if e.get("text"): paras[i]["text"] = e["text"]
        else: paras[i]["deleted"] = True
    for a in (saved or {}).get("adds", []):   # slotted in by time; the script's own keep their order
        at = lambda p: p.get("moved") if p.get("moved") is not None else (p["start"] if p["start"] is not None else p["t"])
        k = next((i for i, p in enumerate(paras) if at(p) > a["start"]), len(paras))
        paras.insert(k, {"t": int(a["start"]), "start": None, "end": None, "moved": a["start"], "text": a["text"], "orig": "", "song": a["text"].startswith("♪"), "key": a["text"][:40], "added": True})
    mu = os.path.join(APP, "assets", "music.json")   # Sean's credits for the episode ("Music by: ..."), offered when naming a song's artist
    artists = list(dict.fromkeys(x[0] for x in json.load(open(mu, encoding="utf-8")).get(name.replace("amv_", "amv:", 1), []))) if os.path.exists(mu) else []
    ip = os.path.join(OUT, "ids", t + ".json")   # Shazam's guesses (identify_songs.py), offered on a song with no artist yet
    ids = [{"start": r["start"], "end": r["end"], "tried": r["tried"], **{k: r["suggest"][0][k] for k in ("artist", "title", "pieces")}}
           for r in json.load(open(ip, encoding="utf-8")) if r["suggest"]] if os.path.exists(ip) else []
    return {"name": t, "ids": ids, "title": ("AMV %s: " % ep["n"] if ep.get("n") is not None else "") + ep.get("title", t), "dur": ep.get("dur"), "artists": artists,
            "paras": paras, "words": words, "marks": saved["marks"] if saved else auto_marks(t, name, paras), "saved": bool(saved), "bin": BIN}


def envelope(t):
    """Peak level per 2 ms, 0-255 on a dB scale, cached in research/songs/env/."""
    p = os.path.join(OUT, "env", t + ".bin")
    if not os.path.exists(p):
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-i", audio_for(FOLDER, t), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True).stdout
        x = np.abs(np.frombuffer(raw, np.float32)); n = int(8000 * BIN); k = len(x) // n
        pk = x[:k * n].reshape(k, n).max(1)
        db = 20 * np.log10(pk + 1e-6)   # -120 .. 0
        open(p, "wb").write(np.clip((db + 60) / 60 * 255, 0, 255).astype(np.uint8).tobytes())
    return open(p, "rb").read()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype, extra=None):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self.send(200, open(os.path.join(HERE, "song_marker.html"), "rb").read(), "text/html; charset=utf-8")
        if path == "/api/shows":
            rows = []
            for t, s, e in shows():
                mp = os.path.join(OUT, t + ".json"); m = json.load(open(mp, encoding="utf-8"))["marks"] if os.path.exists(mp) else None
                rows.append({"name": t, "title": ("AMV %s: " % e["n"] if e.get("n") is not None else "") + e.get("title", t),
                             "songs": len(m) if m is not None else None, "checked": sum(1 for x in m if x.get("checked")) if m else 0})
            return self.send(200, json.dumps(rows).encode(), "application/json")
        m = re.match(r"^/api/show/(\w+)$", path)
        if m and SAFE.match(m.group(1)):
            d = show_data(m.group(1))
            return self.send(200, json.dumps(d).encode(), "application/json") if d else self.send(404, b"no such show", "text/plain")
        m = re.match(r"^/api/env/(\w+)$", path)
        if m and SAFE.match(m.group(1)) and audio_for(FOLDER, m.group(1)):
            return self.send(200, envelope(m.group(1)), "application/octet-stream")
        m = re.match(r"^/api/(menv|venv)/(\w+)$", path)   # the music / the voice on its own (music_env.py), when worked out
        if m and SAFE.match(m.group(2)):
            p = os.path.join(OUT, "env", m.group(2) + (".music.bin" if m.group(1) == "menv" else ".voice.bin"))
            return self.send(200, open(p, "rb").read(), "application/octet-stream") if os.path.exists(p) else self.send(404, b"not yet", "text/plain")
        m = re.match(r"^/audio/(\w+)$", path)
        if m and SAFE.match(m.group(1)) and audio_for(FOLDER, m.group(1)):
            f = audio_for(FOLDER, m.group(1)); size = os.path.getsize(f)
            r = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))   # seeking needs byte ranges
            a, z = (int(r.group(1) or 0), int(r.group(2) or size - 1)) if r else (0, size - 1)
            z = min(z, size - 1, a + 4 * 1024 * 1024 - 1) if r else z
            with open(f, "rb") as fh: fh.seek(a); body = fh.read(z - a + 1)
            return self.send(206 if r else 200, body, "audio/mpeg", {"Accept-Ranges": "bytes", **({"Content-Range": "bytes %d-%d/%d" % (a, z, size)} if r else {})})
        self.send(404, b"not found", "text/plain")
    def do_POST(self):
        m = re.match(r"^/api/marks/(\w+)$", self.path)
        if not (m and SAFE.match(m.group(1)) and audio_for(FOLDER, m.group(1))): return self.send(404, b"not found", "text/plain")
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        marks = [{"start": round(float(x["start"]), 3), "end": round(float(x["end"]), 3), "label": str(x.get("label", ""))[:80], "checked": bool(x.get("checked")),
                  **({"kind": x["kind"]} if x.get("kind") in ("song", "instrumental", "clip", "ad") else {}),
                  **({"artist": str(x["artist"]).strip()[:120]} if str(x.get("artist") or "").strip() else {}),
                  **({"lyric": str(x["lyric"]).strip()[:4000]} if str(x.get("lyric") or "").strip() else {})}
                 for x in d.get("marks", []) if float(x["end"]) > float(x["start"])]
        paras = [{"key": str(x["key"])[:40], "start": round(max(0.0, float(x["start"])), 3)} for x in d.get("paras", [])[:2000]]
        edits = [{"key": str(x["key"])[:40], "at": int(x.get("at", 0)), "text": str(x.get("text") or "").strip()[:4000]} for x in d.get("edits", [])[:2000]]
        adds = [{"start": round(max(0.0, float(x["start"])), 3), "text": str(x["text"]).strip()[:4000]} for x in d.get("adds", [])[:500] if str(x.get("text") or "").strip()]
        tmp = os.path.join(OUT, m.group(1) + ".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f: json.dump({"marks": sorted(marks, key=lambda x: x["start"]), **({"paras": paras} if paras else {}),
                                                              **({"edits": edits} if edits else {}), **({"adds": adds} if adds else {})}, f, ensure_ascii=False, indent=1)
        os.replace(tmp, os.path.join(OUT, m.group(1) + ".json"))   # never a half-written file
        self.send(200, json.dumps({"ok": True, "n": len(marks)}).encode(), "application/json")


if __name__ == "__main__":
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8781
    print("song marker on http://127.0.0.1:%d  (%d shows with audio)" % (port, len(shows())), flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
