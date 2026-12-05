"""The wiki's music page: every song credited to or heard in the shows, and where it plays.
Sources: research/music.json (credits from the show pages and posts) and the ♪ [Artist, "Song"] labels and lyric
lines in research/fixed. Run after make_az.py:  python research/make_music.py  -> research/wiki2/pages/music.md"""
import difflib, glob, json, os, re, unicodedata, urllib.parse
from make_az import ep_link, PAGES, HERE

LINE = re.compile(r"^\[(\d+:\d\d)\]\s?(.*)$")
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", (s or "").lower().replace("&", "and")).encode("ascii", "ignore").decode()).strip()   # "Sigur Rós" = "Sigur Ros"

def ep_key(name):
    """'AMV09' -> 'amv:9', 'amv_oldnumber9' -> 'amv:oldnumber9' (a transcript's file name -> the key in music.json)."""
    m = re.match(r"AMV0?(\d+)$", name)
    return "amv:%d" % int(m.group(1)) if m else "amv:" + name[4:]

def scripts():
    """{episode key: [(time, text)]} from the master transcripts; key as in music.json ('amv:11')."""
    out = {}
    for f in glob.glob(os.path.join(HERE, "fixed", "*.txt")):
        out[ep_key(os.path.basename(f)[:-4])] = [(m2.group(1), m2.group(2)) for l in open(f, encoding="utf-8").read().split("\n") for m2 in [LINE.match(l)] if m2]
    return out

tnorm = lambda s: re.sub(r"^the ", "", norm(s))
secs = lambda t: int(t.split(":")[0]) * 60 + int(t.split(":")[1])
q = lambda *xs: urllib.parse.quote(" ".join(x for x in xs if x))

def lyric(L, t, n):
    """Up to n sung lines from minute t on, as the script has them (the ♪ and [Artist, "Song"] note taken off)."""
    i = next((i for i, (tt, x) in enumerate(L) if tt == t), None)
    out = []
    for tt, x in L[i:] if i is not None else []:
        if not x.startswith("♪") or len(out) >= n: break
        x = re.sub(r"^♪\s*(\[[^\]]*\]\s*)?", "", x).strip()
        if x: out.append(x)
    return out

def links(artist, song):
    """Where to hear it: search links, since exact pages would need each service's API (and some songs aren't there)."""
    k = q(artist, song)
    return ("[Spotify](https://open.spotify.com/search/%s) · [YouTube Music](https://music.youtube.com/search?q=%s) · "
            "[Bandcamp](https://bandcamp.com/search?q=%s)" % (k, k, k))

def plays_md(plays, titles):
    """Each episode with its minutes; a minute plays from there in the app."""
    order = lambda k: (0, int(k[4:])) if k[4:].isdigit() else (1, k)
    return "; ".join((link(k, titles) + " " + ", ".join("[%s](amv://play?ep=%s&t=%d) ([read along](#script/amv-%s@%d))" % (t, k, secs(t), k[4:], secs(t))
                                                         for t in near(ts)[:3])).strip()
                     for k, ts in sorted(plays.items(), key=lambda x: order(x[0])))

def near(ts):
    """Minutes sorted, dropping one within a minute of the one before (a Shazam clip start next to the script's)."""
    out = []
    for t in sorted(set(ts)):
        if not out or secs(t) - secs(out[-1]) >= 60: out.append(t)
    return out

def link(key, titles):
    return ep_link("amv_" + key[4:], titles)

# each artist's own page (research/artist_pages.json: name -> [kind, url]; official site first, Wikipedia for
# historic acts; Sean's credits link old MySpace pages that no longer work). "A & B" headings link each name.
ARTIST_PAGES = json.load(open(os.path.join(HERE, "artist_pages.json"), encoding="utf-8"))

def page_line(a):
    names = [a] if a in ARTIST_PAGES else re.split(r"\s+(?:&|feat\.)\s+", a)
    found = [(n, ARTIST_PAGES[n]) for n in names if n in ARTIST_PAGES]
    if not found: return []
    if len(names) == 1: return ["Their own page: [%s](%s)" % tuple(found[0][1]), ""]
    return ["Their own pages: " + " · ".join("%s, [%s](%s)" % (n, k, u) for n, (k, u) in found), ""]

def build():
    m = json.load(open(os.path.join(HERE, "music.json"), encoding="utf-8"))
    titles = {e["id"]: e["title"] for e in json.load(open(os.path.join(HERE, "..", "assets", "episodes.json"), encoding="utf-8"))["episodes"]}
    S = scripts()
    songs = {}   # (artist, song) -> {episode: [times]}
    def add(artist, song, ep, t=None):
        artist = {"Corinna Repp": "Corrina Repp"}.get(artist.strip(), artist.strip())   # one artist, spelled two ways in the credits
        artist = next((k for k in ARTIST_PAGES if norm(k) == norm(artist)), artist)      # Shazam's "Sigur Rós" -> the credits' "Sigur Ros"
        song = re.sub(r'^from\s+', '', (song or "").strip()).strip('"').strip()          # 'from "String Quartet, No. 9'
        k = (artist, song or None)
        same = next((x for x in songs if norm(x[0]) == norm(k[0]) and (tnorm(x[1]) == tnorm(k[1]) or not x[1] or not k[1])), None)
        if same and not same[1] and k[1]: songs[k] = songs.pop(same); same = k   # a title beats "artist only"
        d = songs.setdefault(same or k, {}); d.setdefault(ep, [])
        if t: d[ep].append(t)
    # ponytail: credits as merged by wiki.py (feed + Sean's sites) from the last build; run wiki.py again after this
    wd = json.load(open(os.path.join(HERE, "wiki", "data.json"), encoding="utf-8"))
    credit_own = set()   # episodes crediting Sherwin's music without naming the song
    for e in wd["episodes"]:
        ep = "amv:" + e["id"][4:]
        for c in e.get("music") or []:
            if re.match(r"sherwin|sleeves", c["artist"], re.I):
                credit_own.add(ep)
                for partner in re.split(r"\s+(?:&|and)\s+", c["artist"])[1:]: add(partner, None, ep)   # "Sherwin Sleeves & Roy Harter" (AMV 47, 49), "... and Angel Olsen" (48): Sean names no song for the partner
            elif not re.match(r"sean hurley", c["artist"], re.I): add(c["artist"], c.get("song"), ep)
    own = {}     # Sherwin's songs: title -> {episode: [times]}
    for ep, L in S.items():
        for t, text in L:
            lab = re.match(r"♪\s*\[([^\],\"]+?)(?:,\s*\"?([^\"\]]+)\"?)?\]", text)
            if not lab or lab.group(1).lower() in ("music", "unclear", "guitar solo"): continue
            who, song = lab.group(1).strip(), (lab.group(2) or "").strip() or None
            if re.match(r"sherwin|sleeves", who, re.I): own.setdefault(song or "Untitled song", {}).setdefault(ep, []).append(t)
            else: add(who, song, ep, t)
    for s in m["sherwinSongs"]:
        if "Ron & Fez" in (s.get("note") or "") or "Ron & Fez" in s["title"]: continue
        title = s["title"]; key = next((k for k in own if norm(k).replace("the ", "") == norm(title).replace("the ", "")), title)
        for ep in s["episodes"]: own.setdefault(key, {}).setdefault(ep, [])
        if len(norm(title).split()) >= 3:     # a long title sung in the lyrics marks where it plays
            for ep, L in S.items():
                hits = [t for t, x in L if x.startswith("♪") and norm(title) in norm(x)]
                if hits: own.setdefault(key, {}).setdefault(ep, []).extend(hits[:1])
    for f in glob.glob(os.path.join(HERE, "songs", "*.json")):   # Michael's song marks, once he names the artist
        ep = ep_key(os.path.basename(f)[:-5])
        for mk in json.load(open(f, encoding="utf-8")).get("marks", []):
            if not mk.get("artist") or mk.get("kind") == "ad": continue
            t = "%02d:%02d" % divmod(int(mk["start"]), 60)
            title = mk.get("label") if mk.get("label") and not re.match(r"♪|instrumental", mk["label"], re.I) else None
            if re.match(r"sherwin|sleeves", mk["artist"], re.I): own.setdefault(title or "Untitled song", {}).setdefault(ep, []).append(t)
            else: add(mk["artist"], title, ep, t)
    # Shazam suggestions (identify_songs.py): only a match whose artist the episode already credits gives a minute;
    # the rest wait for Michael in the song marker.
    for f in glob.glob(os.path.join(HERE, "songs", "ids", "*.json")):
        ep = ep_key(os.path.basename(f)[:-5])
        credited = {norm(a) for (a, s), p in songs.items() if ep in p}
        for r in json.load(open(f, encoding="utf-8")):
            h = r["suggest"][0] if r["suggest"] else None
            if not h: continue
            t = "%02d:%02d" % divmod(int(h["at"][0]), 60)
            if re.match(r"sherwin|sleeves", h["artist"] or "", re.I) and h["pieces"] >= 2:
                key = next((k for k in own if norm(k) == norm(h["title"])), h["title"]); own.setdefault(key, {}).setdefault(ep, []).append(t)
            elif norm(h["artist"]) in credited:
                title = re.sub(r"\s*\([^)]*remaster[^)]*\)", "", h["title"], flags=re.I)
                have = [k for k, p in songs.items() if ep in p and norm(k[0]) == norm(h["artist"])]
                if have and not any(k[1] is None or tnorm(k[1]) == tnorm(title) for k in have):   # Shazam's spelling of a credited song
                    best = max(have, key=lambda k: difflib.SequenceMatcher(None, tnorm(k[1]), tnorm(title)).ratio())
                    if len(have) == 1 or difflib.SequenceMatcher(None, tnorm(best[1]), tnorm(title)).ratio() > .6: title = best[1]
                add(h["artist"], title, ep, t)
    about = {s["title"]: s.get("url") for s in m["sherwinSongs"]}
    return songs, {k: v for k, v in own.items() if v}, titles, S, about, credit_own

def main():
    songs, own, titles, S, about, credit_own = build()
    esc = lambda x: re.sub(r"([\\*_\[\]<>|])", r"\\\1", x)
    out = ["---\nid: music\ntype: topic\nname: Music in the shows\nepisodes: []\nrelated: [sherwin-sleeves, a-z-works]\n"
           "summary: Every song heard in the shows, who made it, where it plays, and where to find it.\n---\n",
           "Every song heard in the shows, by who made it, with the episode and minute where it plays (in the app, a minute "
           "plays the show from there). A minute is given where the script marks the song; otherwise the song is credited to "
           "that episode. Lyrics are as they're heard in the show, so a word may be misheard. Other artists' songs show their "
           "first line; \"read along\" opens the episode's script at that minute for the rest. The listening links search each service, since not "
           "every song is on every one.\n",
           "\n## Sherwin's own songs\n"]
    by_ep = {}   # episode -> [(time, artist, song)]
    for title in sorted(own, key=lambda x: norm(x).replace("the ", "", 1)):
        out += ["### %s" % title, "", "**Where you hear it:** %s  " % plays_md(own[title], titles),
                "**Listen:** %s" % links("Sherwin Sleeves", title) + (" · [about the song](%s)" % about[title] if about.get(title) else "")]
        words = next((w for k in sorted(own[title]) for t in sorted(own[title][k]) for w in [lyric(S.get(k, []), t, 40)] if w), [])
        if words: out += ["", "<details><summary>Lyrics, as heard</summary>", "", "  \n".join(esc(w) for w in words), "", "</details>"]
        out.append("")
        for k, ts in own[title].items(): by_ep.setdefault(k, []).append((min(ts) if ts else "", "Sherwin Sleeves", title))
    out.append("## Other artists\n")
    by = {}
    for (a, s), plays in songs.items(): by.setdefault(a, []).append((s, plays))
    for a in sorted(by, key=lambda x: norm(re.sub(r"^the ", "", x, flags=re.I))):
        out += ["### %s" % a, ""] + page_line(a)
        for s, p in sorted(by[a], key=lambda x: norm(x[0])):
            line = next((w[0] for k in sorted(p) for t in sorted(p[k]) for w in [lyric(S.get(k, []), t, 1)] if w), "")
            line = " ".join(line.split()[:12]) + ("…" if len(line.split()) > 12 else "")
            out += ["- **%s**: %s  " % ('"%s"' % s if s else "Song not named", plays_md(p, titles)),
                    "  " + ("First line: “%s”  \n  " % esc(line) if line else "") + "**Listen:** " + links(a, s)]
            for k, ts in p.items(): by_ep.setdefault(k, []).append((min(ts) if ts else "", a, s))
        out.append("")
    for k in credit_own:
        if not any(a == "Sherwin Sleeves" for _, a, _ in by_ep.get(k, [])): by_ep.setdefault(k, []).append(("", "Sherwin Sleeves", None))
    out.append("## By episode\n")
    order = lambda k: (0, int(k[4:])) if k[4:].isdigit() else (1, k)
    for k in sorted(by_ep, key=order):
        by_ep[k] = sorted(set(by_ep[k]), key=lambda x: (not x[0], x[0], x[1]))   # timed first, in the order they play
        out.append("- %s: %s" % (link(k, titles), "; ".join("%s%s%s" % (a, ', "%s"' % s if s else "", " (%s)" % t if t else "") for t, a, s in by_ep[k])))
    # the player's MUSIC list: [artist, song, "mm:ss" or null, wiki link] per show
    go = lambda a, s: "music/" + (s or ("Sherwin's own songs" if a == "Sherwin Sleeves" else a))
    json.dump({k: [[a, s, t or None, go(a, s)] for t, a, s in v] for k, v in by_ep.items()},
              open(os.path.join(HERE, "..", "assets", "music.json"), "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(PAGES, "music.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("music page: %d of Sherwin's songs, %d other artists, %d songs, %d episodes" % (len(own), len(by), len(songs), len(by_ep)))

if __name__ == "__main__":
    assert norm("Modern Major-General") == norm("Modern Major General") and norm("Belle & Sebastian") == "belle and sebastian"
    L = [("00:00", '♪ [Edith Piaf, "Hymn to Love"] If the sky'), ("00:28", "♪ Of the stars"), ("00:40", "Spoken."), ("00:50", "♪ later")]
    assert lyric(L, "00:00", 9) == ["If the sky", "Of the stars"] and lyric(L, "00:28", 1) == ["Of the stars"] and lyric(L, "09:99", 3) == []
    assert tnorm("The Fox In the Snow") == tnorm("Fox in the Snow")
    assert near(["06:49", "06:47", "08:00"]) == ["06:47", "08:00"]
    assert ep_key("AMV09") == "amv:9" and ep_key("amv_oldnumber9") == "amv:oldnumber9" and secs("10:09") == 609
    main()
