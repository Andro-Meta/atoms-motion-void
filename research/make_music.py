"""The wiki's music page: every song credited to or heard in the shows, and where it plays.
Sources: research/music.json (credits from the show pages and posts) and the ♪ [Artist, "Song"] labels and lyric
lines in research/fixed. Run after make_az.py:  python research/make_music.py  -> research/wiki2/pages/music.md"""
import glob, json, os, re
from make_az import ep_link, PAGES, HERE

LINE = re.compile(r"^\[(\d+:\d\d)\]\s?(.*)$")
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower().replace("&", "and")).strip()

def scripts():
    """{episode key: [(time, text)]} from the master transcripts; key as in music.json ('amv:11')."""
    out = {}
    for f in glob.glob(os.path.join(HERE, "fixed", "*.txt")):
        n = os.path.basename(f)[:-4]; m = re.match(r"AMV0?(\d+)$", n)
        key = "amv:%d" % int(m.group(1)) if m else "amv:" + n[4:]
        out[key] = [(m2.group(1), m2.group(2)) for l in open(f, encoding="utf-8").read().split("\n") for m2 in [LINE.match(l)] if m2]
    return out

def link(key, titles):
    return ep_link("amv_" + key[4:], titles)

def where(plays, titles):
    """'[[AMV 20]] 00:00, 10:09; [[AMV 22]]' from {episode key: [times]}."""
    order = lambda k: (0, int(k[4:])) if k[4:].isdigit() else (1, k)
    return "; ".join((link(k, titles) + " " + ", ".join(sorted(set(ts))[:3])).strip() for k, ts in sorted(plays.items(), key=lambda x: order(x[0])))

def build():
    m = json.load(open(os.path.join(HERE, "music.json"), encoding="utf-8"))
    titles = {e["id"]: e["title"] for e in json.load(open(os.path.join(HERE, "..", "assets", "episodes.json"), encoding="utf-8"))["episodes"]}
    S = scripts()
    songs = {}   # (artist, song) -> {episode: [times]}
    def add(artist, song, ep, t=None):
        artist = {"Corinna Repp": "Corrina Repp"}.get(artist.strip(), artist.strip())   # one artist, spelled two ways in the credits
        song = re.sub(r'^from\s+', '', (song or "").strip()).strip('"').strip()          # 'from "String Quartet, No. 9'
        k = (artist, song or None)
        same = next((x for x in songs if norm(x[0]) == norm(k[0]) and (norm(x[1]) == norm(k[1]) or not x[1] or not k[1])), None)
        if same and not same[1] and k[1]: songs[k] = songs.pop(same); same = k   # a title beats "artist only"
        d = songs.setdefault(same or k, {}); d.setdefault(ep, [])
        if t: d[ep].append(t)
    # ponytail: credits as merged by wiki.py (feed + Sean's sites) from the last build; run wiki.py again after this
    wd = json.load(open(os.path.join(HERE, "wiki", "data.json"), encoding="utf-8"))
    for e in wd["episodes"]:
        ep = "amv:" + e["id"][4:]
        for c in e.get("music") or []:
            if not re.match(r"sherwin|sleeves|sean hurley", c["artist"], re.I): add(c["artist"], c.get("song"), ep)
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
    return songs, {k: v for k, v in own.items() if v}, titles

def main():
    songs, own, titles = build()
    out = ["---\nid: music\ntype: topic\nname: Music in the shows\nepisodes: []\nrelated: [sherwin-sleeves, a-z-works]\n"
           "summary: Every song heard in the shows, who made it, and where it plays.\n---\n",
           "Every song heard in the shows, by who made it, with the episode and minute where it plays. "
           "A minute is given where the script marks the song; otherwise the song is credited to that episode.\n",
           "\n## Sherwin's own songs\n"]
    for title in sorted(own, key=lambda x: norm(x).replace("the ", "", 1)):
        out.append("- **%s**: %s" % (title, where(own[title], titles)))
    out.append("\n## Other artists\n")
    by = {}
    for (a, s), plays in songs.items(): by.setdefault(a, []).append((s, plays))
    for a in sorted(by, key=lambda x: norm(re.sub(r"^the ", "", x, flags=re.I))):
        items = sorted(by[a], key=lambda x: norm(x[0]))
        if len(items) == 1:
            s, p = items[0]; out.append("- **%s**%s: %s" % (a, ', "%s"' % s if s else "", where(p, titles)))
        else:
            out.append("- **%s**" % a)
            out += ['  - %s: %s' % ('"%s"' % s if s else "(song not named)", where(p, titles)) for s, p in items]
    open(os.path.join(PAGES, "music.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("music page: %d of Sherwin's songs, %d other artists, %d songs" % (len(own), len(by), len(songs)))

if __name__ == "__main__":
    assert norm("Modern Major-General") == norm("Modern Major General") and norm("Belle & Sebastian") == "belle and sebastian"
    main()
