"""Put the wiki inside the app (assets/wiki/) and the per-episode song lists in assets/music.json.
Run after research/wiki.py:  python research/bundle_wiki.py
- assets/wiki/index.html  = research/wiki/index.html, loading marked.min.js and data.js locally (works offline)
- assets/wiki/data.js     = window.WIKI_DATA = <research/wiki/data.json>
- assets/music.json       = {"amv:14": [["Erik Satie", "Gnossienne No. 4"], ["Feist", null], ...], ...}  (app ids)"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..")
OUT = os.path.join(APP, "assets", "wiki")


COMMON = set("""The A An And Old New Little Great Big Good Bad Mister Mr Mrs Miss Lady Lord Home Black White Green Blue Red
Grey Gray Water Snow Fire Moon Star Stars Sun Night Day Time Box Hat Coat Bear Bird Dog Cat Horse Tree Trees House Room
Cave Pond Lake River Road Street Field Farm Shed Bench Benches Clock Key Lamp Radio Rock Cabin Park Town Church School
Station Store Shop Mill Hall Library Island Mountain Woods Forest Bridge Trestle Door Window Father Mother Brother
Sister Boy Girl Man Woman Children Sean""".split())

COMMON |= {"Atoms", "Motion", "Void"}   # the show's title, said at the top of every episode ("You're listening to Atoms, Motion & the Void")
COMMON |= {"Unputdownable"}   # Sean's 2024 serial shares its name with AMV 13: never link the word in a script

def mentions(data, links):
    """{"amv-14": {page id: seconds}}: when each in-story page is first named in a show's read-along script (the start
    of the paragraph that names it), so the wiki meets it as the story reaches it, not when the show starts. Same name
    rules as the app's "who's here now": whole words, lyrics skipped, Sherwin left out (the narrator: he is met from
    the first second), and a name counts only for a page that lists that show."""
    pat = re.compile(r"(?<![\w'])(" + "|".join(re.escape(n) for n, *_ in links if not (n.startswith("Sherwin") or n == "Sleeves")) + r")(?![\w])")
    ids = {l[0]: l[1] for l in links}
    alt = {l[0]: l[3] for l in links if len(l) > 3}   # a shared name: which person this show means
    eps_of = {p["id"]: set(p.get("episodes") or []) for p in data["pages"]}
    out, d = {}, os.path.join(APP, "assets", "scripts")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".txt"): continue
        ep, seen = f[:-4].replace("_", "-"), {}
        for line in open(os.path.join(d, f), encoding="utf-8"):
            t, _, text = line.partition("\t")
            if text.startswith("♪"): continue
            for m in pat.finditer(text):
                pid = alt.get(m.group(1), {}).get("amv:" + ep[4:], ids[m.group(1)])
                if ep in eps_of.get(pid, ()) and pid not in seen: seen[pid] = int(float(t))
        # not named as a link would be (capitalised): its own names in any case ("the vicar", "the dry river"), then the
        # earliest time its page cites for this show ("[[AMV 27]] 04:00", "(19:00-19:20)" after it) for pages described
        # but never named. Only for pages that list the show, so a common word can't reveal the wrong page.
        script = None
        for p in data["pages"]:
            if p["id"] in seen or ep not in eps_of[p["id"]] or p.get("type") not in INSTORY or p["id"] == "sherwin-sleeves": continue
            if script is None: script = [(int(float(t)), x.lower()) for t, _, x in (l.partition("\t") for l in open(os.path.join(d, f), encoding="utf-8")) if not x.startswith("♪")]
            own = [n for n in (re.sub(r"^the ", "", (x or "").strip().strip('"').lower()) for x in [p.get("name")] + list(p.get("aka") or [])) if len(n) >= 5 and n.title() not in COMMON]
            hits = [t for t, x in script if any(re.search(r"(?<![\w'])" + re.escape(n) + r"(?![\w])", x) for n in own)][:1]
            hits += [s for s in cites(p.get("body", ""), one_show(p)).get(ep, [])]
            if hits: seen[p["id"]] = min(hits)
        if seen: out[ep] = seen
    return out


one_show = lambda p: p["episodes"][0] if len(p.get("episodes") or []) == 1 else None   # its bare times are that show's
INSTORY = ("character", "place", "thing", "organisation", "story", "theme")   # themes: by their cited times


def cites(body, default=None):
    """{show id: [seconds, ...]}: the times a page cites, each for the show named last before it in its paragraph.
    default: a page in only one show writes bare times for it ("All timestamps below are from ...")."""
    out = {}
    for para in body.split("\n"):
        ep = default
        for m in re.finditer(r"\[\[(AMV ?(\d+)|amv[_-]([a-z0-9]+))(?:\|[^\]]*)?\]\]|(?<![\d:])(\d{1,3}):(\d\d)(?![\d:])", para):
            if m.group(1): ep = "amv-" + (m.group(2) or m.group(3))
            elif ep: out.setdefault(ep, []).append(int(m.group(4)) * 60 + int(m.group(5)))
    return out


def test_cites():
    c = cites("He stops him ([[AMV 16]] 17:48-19:45), then waits (19:00).\nIn [[amv_thestarlightexpress|Starlight]] 58:12.\n12:00 alone.")
    assert c == {"amv-16": [1068, 1185, 1140], "amv-thestarlightexpress": [3492]}, c
    assert cites("Carl ([[amv_thestarlightexpress|SE]] 108:13).") == {"amv-thestarlightexpress": [6493]}   # the long specials run past 99 minutes
    assert cites("She waves (09:47).", "amv-x") == {"amv-x": [587]} and cites("She waves (09:47).") == {}   # a one-show page's bare times


def wiki_links(data):
    """[name, page id] pairs for highlighting names in the app's scripts: the in-story pages (characters, places,
    things, groups, stories), by their name and other names. Longest first; generic words left out."""
    pairs, claim = {}, {}
    for p in data["pages"]:
        if p.get("type") not in ("character", "place", "thing", "organisation", "story"): continue
        for n in [p.get("name", "")] + list(p.get("aka") or []):
            n = (n or "").strip().strip('"')
            n = re.sub(r"^(the|The) ", "", n) if p.get("type") != "story" else n
            if len(n) < 4 or not n[0].isupper() or n in COMMON or "…" in n: continue
            if " " not in n and n.lower() in ("lemon", "sherwin"): pass   # the town and the man: worth linking
            pairs.setdefault(n, p["id"]); claim.setdefault(n, []).append(p)
    title = {p["id"]: p.get("name", "") for p in data["pages"]}   # third field: the page's own title, for chips in the player
    out = []
    for n, i in pairs.items():
        # fourth field, only for a name two people share ("Albert", "Gerald"): {"amv:26": page id} where a show means
        # someone other than the default. Of the pages listing that show, the one in fewest shows (the more particular one) wins.
        by_ep = {}
        for p in claim[n]:
            for ep in p.get("episodes") or []:
                by_ep.setdefault(ep, []).append(p)
        alt = {"amv:" + ep[4:]: min(ps, key=lambda q: len(q.get("episodes") or []))["id"] for ep, ps in by_ep.items()}
        alt = {k: v for k, v in alt.items() if v != i}
        out.append([n, i, title.get(i, n)] + ([alt] if alt else []))
    return sorted(out, key=lambda x: -len(x[0]))

def test_shared_name():
    pages = [{"id": "a1", "type": "character", "name": "Albert (Edna's husband)", "aka": ["Albert"], "episodes": ["amv_19", "amv_20"]},
             {"id": "a2", "type": "character", "name": "Albert (Budgie's brother)", "aka": ["Albert"], "episodes": ["amv_26"]}]
    l = {x[0]: x for x in wiki_links({"pages": pages})}
    assert l["Albert"][1] == "a1" and l["Albert"][3] == {"amv:26": "a2"}, l["Albert"]

def player_guide(data):
    """For the player's lower half, per show: the stories it belongs to (with part number and a spoiler-free premise)
    and the wiki pages for the people, places and things in it (places with their map), most-appearing first."""
    s = open(os.path.join(HERE, "wiki", "explore.js"), encoding="utf-8").read()
    atlas = json.loads(s[s.index("=") + 1:].strip().rstrip(";"))["atlas"]
    on_map = {}
    for m in sorted(atlas, key=lambda m: m["id"] == "world"):   # a town map before the world map
        for pl in m["places"]: on_map.setdefault(pl["id"], m["id"])
    norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    premises = {}   # each show's own spoiler-free setup, written from the summaries (research/premises_a.json, _b.json)
    for f in ("premises_a.json", "premises_b.json"):
        if os.path.exists(os.path.join(HERE, f)): premises.update(json.load(open(os.path.join(HERE, f), encoding="utf-8")))
    stories = {norm(p["name"]): p for p in data["pages"] if p["type"] == "story"}
    group_page = {norm(p["name"]): p for p in data["pages"] if p["type"] == "story"}
    parts = {a["name"]: a["parts"] for a in data["arcs"]}
    def best_page(eps):   # the app's arc names differ from the wiki's ("Barrel-Bain (a First Account chapter)"): match on shared episodes
        eps = set(eps); best, score = None, 0.5
        for p in data["pages"]:
            if p["type"] != "story" or not eps: continue
            have = set(p.get("episodes", []))
            j = len(eps & have) / len(eps | have) if have else 0
            if j >= score: best, score = p, j
        return best
    kinds = {"character": "people", "place": "places", "thing": "things", "organisation": "things"}
    out = {}
    for e in data["episodes"]:
        if e.get("missing"): continue
        ep, st = e["id"], []
        for a in e.get("arcs", []):
            p = stories.get(norm(a)) or best_page(parts.get(a, []))
            if not p: continue
            ps = parts.get(a, [])
            st.append({"id": p["id"], "name": p["name"], "premise": p.get("premise") or "", "part": ps.index(ep) + 1 if ep in ps else 0, "of": len(ps)})
        for p in data["pages"]:   # a story page that lists this show without the app's arc naming it (Captain Atomic in the Stalwarts)
            if (e["n"] is None or len(p.get("episodes", [])) <= 2) and p["type"] == "story" and ep in p.get("episodes", []) and all(x["id"] != p["id"] for x in st) and len(p["episodes"]) < 12:   # specials only: a numbered episode's story pages also list setup and echoes
                st.append({"id": p["id"], "name": p["name"], "premise": (p.get("premise") or "") if len(p.get("episodes", [])) > 1 else "", "part": 0, "of": 0})   # a one-show story: its premise would repeat the show's own
        g = group_page.get(norm(e.get("group", "")))
        if g and all(x["id"] != g["id"] for x in st):
            st.append({"id": g["id"], "name": g["name"], "premise": g.get("premise") or "", "part": 0, "of": 0})
        st.sort(key=lambda x: x["of"] or 999)   # the tightest story first: a chapter before its serial
        ents = {"people": [], "places": [], "things": []}
        for p in data["pages"]:
            k = kinds.get(p["type"])
            if k and ep in p.get("episodes", []):
                ents[k].append((len(p["episodes"]), p))
        res = {"stories": st, "premise": premises.get("amv:" + ep[4:], "")}
        for k, l in ents.items():
            l.sort(key=lambda x: (-x[0], x[1]["name"]))
            res[k] = [[p["id"], p["name"]] + ([("map/%s/%s" % (on_map[p["id"]], p["id"]))] if p["id"] in on_map else []) for _, p in l[:16]]
        out["amv:" + ep[4:]] = res
    return out

def main():
    test_shared_name(); test_cites()
    os.makedirs(OUT, exist_ok=True)
    page = open(os.path.join(HERE, "wiki", "index.html"), encoding="utf-8").read()
    import shutil as _sh, subprocess, tempfile   # the page's script must parse (a stray comment once swallowed half a line)
    if _sh.which("node"):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f: f.write(page[page.rindex("<script>") + 8:page.rindex("</script>")])
        r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True); os.unlink(f.name)
        assert r.returncode == 0, "index.html script does not parse: " + r.stderr[-800:]
    cdn = re.search(r'<script src="https://cdn\.jsdelivr\.net/npm/marked@[^"]+"></script>', page)
    assert cdn, "marked CDN tag not found"
    page = page.replace(cdn.group(0), '<script src="marked.min.js"></script>\n<script src="data.js"></script>')
    # the fonts too: assets/wiki/fonts holds the Latin woff2 files and fonts.css (downloaded once from Google Fonts)
    page, n = re.subn(r'<link[^>]+href="https://fonts\.googleapis\.com/[^"]+"[^>]*>', '<link rel="stylesheet" href="fonts/fonts.css">', page)
    assert n == 1 and os.path.exists(os.path.join(OUT, "fonts", "fonts.css")), "Google Fonts link or assets/wiki/fonts missing"
    page = re.sub(r'<link[^>]+href="https://fonts\.gstatic\.com"[^>]*>\s*', "", page)   # its preconnect hint
    assert "https://" not in re.sub(r"(href|src)=\"https://(radioghost|www\.atomsmotion|atomsmotion)[^\"]*\"", "", page.split("<script>")[0]), "page head still loads something online"
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
    import shutil, explore_data   # explore features: script lines, sayings, map (research/wiki/explore.js)
    explore_data.main(); shutil.copy(os.path.join(HERE, "wiki", "explore.js"), os.path.join(OUT, "explore.js"))
    data = json.load(open(os.path.join(HERE, "wiki", "data.json"), encoding="utf-8"))
    data["mentions"] = mentions(data, wiki_links(data))
    with open(os.path.join(OUT, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.WIKI_DATA = "); json.dump(data, f, ensure_ascii=False); f.write(";\n")
    assert os.path.exists(os.path.join(OUT, "marked.min.js")), "assets/wiki/marked.min.js missing"
    music = {}
    for e in data["episodes"]:
        if e.get("missing") or not e.get("music"): continue
        music["amv:" + e["id"][4:]] = [[c["artist"], c.get("song")] for c in e["music"]]
    json.dump(music, open(os.path.join(APP, "assets", "music.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(data.get("postcards", []), open(os.path.join(APP, "assets", "postcards.json"), "w", encoding="utf-8"), ensure_ascii=False)   # the app's postcard reveals read this, not data.js
    guide = player_guide(data)
    json.dump(guide, open(os.path.join(APP, "assets", "player.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("player.json: %d shows" % len(guide))
    links = wiki_links(data)
    json.dump(links, open(os.path.join(APP, "assets", "wikilinks.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("wikilinks.json: %d names" % len(links))
    print("assets/wiki: %d pages, data.js %d KB; music.json: %d shows" % (
        len(data["pages"]), os.path.getsize(os.path.join(OUT, "data.js")) // 1024, len(music)))


if __name__ == "__main__":
    main()
