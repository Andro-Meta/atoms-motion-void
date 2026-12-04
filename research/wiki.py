"""Build the fan wiki's data (research/wiki/data.json) from the research files.
Pages come from: summaries/*.md (episode guide), first-account.md, sites.md, the app's episode list and story arcs.
Run from amv-app:  python research/wiki.py   (then publish research/wiki/index.html with data.json beside it)"""
import json, os, re
import names   # correct spellings; drops whisper notes from reader-facing text

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..")


def read(p):
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def section(md, title_start):
    """The text of the '## <title...>' section (up to the next '## ')."""
    m = re.search(r"^## " + re.escape(title_start) + r".*?$\n(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1).strip() if m else ""


def credits(blurb):
    """'Music by: A (Song), B, C (X, Y) & D (Z)' -> [{artist, song}]. Song is None where only the artist is named."""
    m = re.search(r"Music [Bb]y:?\s*(.*)", blurb, re.S)
    if not m: return []
    text = re.split(r"\*|\bHome \||This is Part|\n", m.group(1))[0].strip().rstrip(".")
    parts, depth, cur = [], 0, ""
    for ch in text:   # split on commas outside brackets
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0: parts.append(cur); cur = ""
        else: cur += ch
    parts.append(cur)
    out = []
    for p in parts:
        for q in re.split(r"(?<=\))\s*&\s*", p):   # "X (a) & Y (b)" is two credits; "Budd & Eno" stays one
            q = re.sub(r"^\s*(and|&)\s+", "", q.strip()).strip()
            if not q: continue
            mm = re.match(r"^(.*?)\s*\((.*)\)\s*$", q)
            artist, song = (mm.group(1).strip(), mm.group(2).strip().strip("'\"")) if mm else (q, None)
            if song: song = re.sub(r"\s*'?\s*www\.\S+", "", song).strip("'\" ") or None   # "Tubby's Tabloid' www.lidemba.com"
            if not artist and out and song: out[-1]["song"] = song; continue   # "Biosphere, (Disparu)"
            if artist: out.append({"artist": artist, "song": song})
    return out


def arcs():
    src = read(os.path.join(APP, "src", "java", "com", "sherwinsleeves", "amv", "MainActivity.java"))
    out = []
    for m in re.finditer(r'^\s*"([^"|]+)\|([^"|]*)\|([^"|]+)\|((?:[^"\\]|\\.)*)",', src, re.M):
        note = m.group(4).encode().decode("unicode_escape").encode("latin-1").decode("utf-8")
        out.append({"name": m.group(1), "ids": m.group(3).split(), "note": note})
    return out


def app_lists():
    """The app's SERIALS (arcs that are a fold of their own) and BESIDE (special id -> episode id it is listed after)."""
    src = read(os.path.join(APP, "src", "java", "com", "sherwinsleeves", "amv", "MainActivity.java"))
    serials = re.findall(r'"([^"]+)"', re.search(r"SERIALS = .*?asList\((.*?)\)\);", src, re.S).group(1))
    beside = dict(re.findall(r'\{"(amv:[^"]+)", "(amv:[^"]+)", "[^"]*"\}', re.search(r"BESIDE = \{(.*?)\};", src, re.S).group(1)))
    return serials, beside


# The guide's groups, in order: the same folds as the app's Listen page (Episodes, then Specials)
ORDER = ["The Old Numbers", "Before the First Account", "The First Account", "The Second Account", "The Fingerprints of the Fallen Down",
         "Night Stories", "Later episodes", "The Bellwether Dispatch", "Unputdownable", "One Fell Swoop", "Stand-alone specials"]


def group_of(e, A, serials, beside, byid):
    """Its serial, else the episode it is listed beside, else Sean's grouping (AMV 48 opens Fingerprints, so the Second Account is 25-47 here)."""
    for a in A:
        if a["name"] in serials and e["id"] in a["ids"]: return a["name"]
    if e["id"] in beside: return group_of(byid[beside[e["id"]]], A, serials, beside, byid)
    if e["special"]: return "Stand-alone specials"
    return "Before the First Account" if e["n"] <= 3 else "The Second Account" if e["n"] <= 48 else "Later episodes"


PREMISES = {}
for _f in ("premises_a.json", "premises_b.json"):
    if os.path.exists(os.path.join(HERE, _f)): PREMISES.update(json.load(open(os.path.join(HERE, _f), encoding="utf-8")))


def books():
    """research/books/<page id>.md: the books in the story, readable once you've heard where they turn up.
    '# title', then '## '/'### ' sections; '*Unlocks: AMV n*' under a heading (or before the first one, for the book)
    holds it back until AMV n is heard. Draft notes (a first italic line starting '*⟦' or '*Draft') are dropped."""
    out, d = {}, os.path.join(HERE, "books")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith(".md"): continue
        title, unlock, secs, cur = "", None, [], {"h": "", "lv": 2, "unlock": None, "body": []}
        for ln in read(os.path.join(d, f)).splitlines():
            m = re.match(r"^\*Unlocks: AMV (\d+)", ln)
            if ln.startswith("# "): title = ln[2:].strip()
            elif re.match(r"^\*(⟦|Draft)", ln) or ln.strip() == "---": continue
            elif m:
                if cur["h"] or secs: cur["unlock"] = "amv-" + m.group(1)
                else: unlock = "amv-" + m.group(1)
            elif re.match(r"^#{2,3} ", ln):
                secs.append(cur); cur = {"h": ln.lstrip("#").strip(), "lv": ln.index(" "), "unlock": None, "body": []}
            else: cur["body"].append(ln)
        secs.append(cur)
        secs = [dict(x, body="\n".join(x["body"]).strip()) for x in secs]
        out[f[:-3]] = {"title": title, "unlock": unlock, "sections": [x for x in secs if x["h"] or x["body"]]}
    return out


def test_books():
    b = books()
    assert set(b) >= {"streamlines-of-the-futurist", "bodhi-seti-satva"}, b.keys()
    s = b["streamlines-of-the-futurist"]
    assert s["unlock"] == "amv-12" and s["title"] == "Streamlines of the Futurist", s["unlock"]
    h = {x["h"]: x for x in s["sections"]}
    assert h["Honolican"]["unlock"] == "amv-12" and h["Clue"]["unlock"] == "amv-41" and h["Overseer"]["unlock"] is None
    assert not any("Draft" in x["body"] or "marks text taken" in x["body"] for x in s["sections"])
    assert b["bodhi-seti-satva"]["unlock"] == "amv-18"


def main():
    test_books()
    d = json.load(open(os.path.join(APP, "assets", "episodes.json"), encoding="utf-8"))
    A = arcs()
    serials, beside = app_lists()
    byid = {e["id"]: e for e in d["episodes"]}
    eps = []
    for e in d["episodes"]:
        name = re.sub(r"[^A-Za-z0-9]", "_", e["id"])
        summ = read(os.path.join(HERE, "summaries", name + ".md"))
        summ = names.strip_notes(re.sub(r"^# .*\n", "", summ).strip(), names.rules_for(name))   # the page draws its own title
        has_tr = os.path.exists(os.path.join(HERE, "transcripts", name + ".txt")) or \
            (not e["special"] and os.path.exists(os.path.join(HERE, "transcripts", "AMV%02d.txt" % e["n"])))
        group = group_of(e, A, serials, beside, byid)
        eps.append({"id": name.replace("_", "-"), "n": None if e["special"] else e["n"], "title": e["title"], "blurb": e["desc"],
                    "after": byid[beside[e["id"]]]["n"] if e["id"] in beside else None,
                    "art": e.get("art", ""),
                    "premise": PREMISES.get(e["id"], ""),   # the show's own setup, spoiler-free   # the episode's cover, shown on its page (online only)   # listed just after this episode
                    "date": e["date"][5:16].lstrip("0"), "dur": e["dur"], "group": group, "summary": summ, "transcribed": has_tr,
                    "arcs": [a["name"] for a in A if e["id"] in a["ids"]],
                    "music": [dict(c, source="podcast feed") for c in credits(e["desc"])]})
    for n, t, why in [(38, "The Orwell Storyteller, Part 3", "Written in 2009 for a public-radio pitch, never produced."),
                      (39, "(untitled)", "A stand-alone story, written in 2009 but never produced.")]:
        eps.append({"id": "amv-%d" % n, "n": n, "title": t, "blurb": why, "date": "", "dur": 0, "group": "The Second Account",
                    "summary": "", "transcribed": False, "arcs": [], "music": [], "missing": True})
    for n, why in [(1, "Linked from atomsmotion.com (\"impromptu1\") but the file was gone by 2016 and was never archived."),
                   (2, "Linked (\"impromptu2\") but the file was gone by 2016 and was never archived."),
                   (3, "Linked (\"sleeves1\") but the file was gone by 2016 and was never archived."),
                   (4, "Linked (\"impromptu4\") but the file was gone by 2016 and was never archived."),
                   (5, "Listed on the Old Numbers page from March 2007 on, but never linked: it was never posted."),
                   (6, "Linked (\"ON6\") but the file was gone by 2016 and was never archived."),
                   (11, "\"A Walk in the Snow Woods\", December 11, 2007. Linked (\"on11\") but the file was gone by 2016 and was never archived.")]:
        eps.append({"id": "amv-oldnumber%d" % n, "n": None, "on": n, "title": "Old Number %d" % n + (": A Walk in the Snow Woods" if n == 11 else ""),
                    "blurb": why, "date": "", "dur": 0, "group": "The Old Numbers", "summary": "", "transcribed": False,
                    "arcs": [], "music": [], "missing": True})
    for x in eps:
        m = re.match(r"amv-oldnumber(\d+)$", x["id"])
        if m: x["on"] = int(m.group(1))
    eps.sort(key=lambda x: (ORDER.index(x["group"]), x.get("on") or x["n"] or (x["after"] + 0.5 if x.get("after") else 0)))
    extra = json.loads(read(os.path.join(HERE, "music.json")) or "{}")   # credits found on Sean's sites
    for x in eps:
        key = "amv:" + x["id"][4:]
        have = {(c["artist"].lower(), (c["song"] or "").lower()) for c in x.get("music", [])}
        for c in extra.get("credits", {}).get(key, []):
            if (c["artist"].lower(), (c.get("song") or "").lower()) not in have:
                x.setdefault("music", []).append({"artist": c["artist"], "song": c.get("song"), "source": c.get("source", "")})
    ALIAS = {"Sleeves": "Sherwin Sleeves", "Corinna Repp": "Corrina Repp"}   # Sean's own spellings in the credits (amvshows.htm: AMV 22, AMV 32)
    played = json.loads(read(os.path.join(HERE, "..", "assets", "music.json")) or "{}")
    for x in eps:   # the blurb and the spoken credits can name the same artist two ways
        key = lambda n: re.sub(r"[^a-z]", "", n.lower())
        solo = {key(c["artist"]) for c in x.get("music", [])}
        out, seen = [], set()
        for c in x.get("music", []):
            parts = [p.strip() for p in c["artist"].split("&")]
            if len(parts) > 1 and any(key(p) in solo for p in parts):   # "Breathe Owl Breathe & Max Richter" + "Max Richter"
                c = dict(c, artist=" & ".join(p for p in parts if key(p) not in solo) or c["artist"])
            if key(c["artist"]) in seen:   # keep the properly spaced spelling ("Sam Amidon" over "Samamidon")
                for i, o in enumerate(out):
                    if key(o["artist"]) == key(c["artist"]) and c["artist"].count(" ") > o["artist"].count(" "):
                        out[i] = dict(o, artist=c["artist"], song=o.get("song") or c.get("song"))
                continue
            seen.add(key(c["artist"])); out.append(c)
        # the player's song list (assets/music.json, make_music.py, every row a link that lands on the music page): the
        # same rows here, with Shazam-found names and minutes; a credit spelled differently from it stays as plain text
        rows = played.get("amv:" + x["id"][4:], [])
        has = {key(r[0]) for r in rows}
        x["music"] = [{"artist": r[0], "song": r[1], "at": r[2], "go": r[3]} for r in rows] + [c for c in out if not all(key(ALIAS.get(a, a)) in has for a in (re.split(r"\s+(?:&|and)\s+", c["artist"]) if re.match(r"sherwin", c["artist"], re.I) else [c["artist"]]))]
    fa = names.strip_notes(read(os.path.join(HERE, "first-account.md")))
    sites = read(os.path.join(HERE, "about.md"))   # reader-facing; sites.md keeps the raw research notes
    data = {
        "episodes": eps,
        "groups": [g for g in ORDER if any(x["group"] == g for x in eps)],
        "arcs": [{"name": a["name"], "note": a["note"], "parts": [re.sub(r"[^A-Za-z0-9]", "-", i) for i in a["ids"]]} for a in A],
        "firstAccount": re.sub(r"^# .*\n", "", fa).strip(),
        "faBrief": section(fa, "1."),
        "characters": section(fa, "4."),
        "themes": section(fa, "5."),
        "open": section(fa, "6."),
        "sherwinSongs": extra.get("sherwinSongs", []),
        "sites": re.sub(r"^# .*\n", "", sites).strip(),
        "pages": pages(),
        "postcards": json.loads(read(os.path.join(HERE, "postcards.json")) or "[]"),
        "portraits": json.loads(read(os.path.join(HERE, "portraits.json")) or "[]"),
        "thingGroup": json.load(open(os.path.join(HERE, "thing_groups.json"), encoding="utf-8")),   # Things & societies split: objects / writing / roles / societies
        "placeArt": sorted(f[:-5] for f in os.listdir(os.path.join(HERE, "..", "assets", "wiki", "places")) if f.endswith(".webp")) if os.path.isdir(os.path.join(HERE, "..", "assets", "wiki", "places")) else [],   # page ids with a place picture (make_ui_art.py)
        "books": books(),   # the books in the story (research/books, see books())
        "pinFix": json.loads(read(os.path.join(HERE, "map_pins.json")) or "{}"),   # where pins sit on the painted maps
        "mapArt": sorted(f[4:-5] for f in os.listdir(os.path.join(HERE, "..", "assets", "wiki", "maps")) if f.endswith(".webp")) if os.path.isdir(os.path.join(HERE, "..", "assets", "wiki", "maps")) else [],   # maps with a painted background   # page ids with a portrait (make_portraits.py)   # the Bellwether postcards (a hidden feature)
    }
    # "First appears" is the earliest show a page lists, in listening order: typed by hand it drifted (19 pages named a
    # later show while listing an earlier one, e.g. Young Sherwin "first" in AMV 43 though he is in AMV 5)
    order = {e["id"]: i for i, e in enumerate(eps)}
    for p in data["pages"]:
        listed = [x for x in p["episodes"] if x in order]
        if listed: p["first"] = min(listed, key=order.get)
    os.makedirs(os.path.join(HERE, "wiki"), exist_ok=True)
    with open(os.path.join(HERE, "wiki", "data.json"), "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False)   # closed before anything reads it
    print("wiki/data.json: %d episodes (%d summarised), %d arcs, %d KB" % (
        len(eps), sum(1 for x in eps if x["summary"]), len(A), os.path.getsize(os.path.join(HERE, "wiki", "data.json")) // 1024))


def front_matter(text):
    """'---\\nkey: value\\nlist: [a, "b c"]\\n---\\nbody' -> (dict, body). A small YAML subset: enough for the page headers."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m: return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if not sep or not k.strip() or line.startswith(" "): continue
        v = re.sub(r"\s+#.*$", "", v).strip()   # trailing "# comment"
        if v.startswith("["):
            # an item is "quoted" (commas inside stay; \" is a quote mark) or runs to the next comma. The space after each
            # comma is skipped first: matched as part of a bare item, it split "Main Street, Lemon" in two (16 lists did)
            meta[k.strip()] = [x.strip().strip("'\"").replace('\\"', '"') for x in re.findall(r'\s*("(?:[^"\\]|\\.)*"|\'[^\']*\'|[^,\[\]]+)', v) if x.strip()]
        else:
            meta[k.strip()] = v.strip("'\"")
    return meta, m.group(2).strip()


def pages():
    """research/wiki2/pages/*.md -> [{id, type, name, aka, episodes, first, related, summary, body}]"""
    out, d = [], os.path.join(HERE, "wiki2", "pages")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith(".md"): continue
        meta, body = front_matter(read(os.path.join(d, f)))
        pid = meta.get("id") or f[:-3]
        R = names.rules_for(pid)   # [] for a story outside AMV: its names are its own
        out.append({"id": pid, "type": meta.get("type", "topic"), "name": meta.get("name", pid), "aka": [a for a in meta.get("aka", []) if names.fix(a, R) == a],   # never show a misspelling as a name
                    "alt": [a for a in meta.get("aka", []) if names.fix(a, R) != a],   # ...but keep it findable in search
                    "episodes": [e.replace("_", "-") for e in meta.get("episodes", []) if isinstance(meta.get("episodes"), list)],
                    "first": meta.get("first", "").replace("_", "-"), "related": meta.get("related", []),
                    "summary": names.fix(meta.get("summary", ""), R), "premise": names.fix(meta.get("premise", ""), R), "body": names.fix(body, R)})
    return out


def test():
    m, b = front_matter('---\nid: x\naka: ["Mr. B", Bee]\nepisodes: [amv_4, amv_6]   # comment\nsummary: Hi: there\n---\nBody')
    assert m == {"id": "x", "aka": ["Mr. B", "Bee"], "episodes": ["amv_4", "amv_6"], "summary": "Hi: there"} and b == "Body", (m, b)
    m, _ = front_matter('---\naka: ["the main street", "Main Street, Lemon", "Elizabeth \\"Budgie\\" Halliday"]\n---\n')
    assert m["aka"] == ["the main street", "Main Street, Lemon", 'Elizabeth "Budgie" Halliday'], m   # commas inside quotes stay
    c = credits("x. Music by: Biosphere (Rotation), Kenny Baker, Robert Rich, (Beyond Part 1), Tim Hecker (Harmony in Blue, Chimera), "
                "Piano Magic (Son de Mar) & Big Black (Kerosene), Harold Budd & Brian Eno, and Low. *Broadcast on NHPR")
    assert c[0] == {"artist": "Biosphere", "song": "Rotation"}, c
    assert c[1] == {"artist": "Kenny Baker", "song": None}, c
    assert c[2] == {"artist": "Robert Rich", "song": "Beyond Part 1"}, c          # stray comma before the title
    assert c[3]["song"] == "Harmony in Blue, Chimera", c                          # comma inside brackets kept
    assert c[4]["artist"] == "Piano Magic" and c[5] == {"artist": "Big Black", "song": "Kerosene"}, c
    assert c[6]["artist"] == "Harold Budd & Brian Eno" and c[7]["artist"] == "Low", c
    assert credits("no credits here") == []
    print("ok")


if __name__ == "__main__":
    import sys
    test() if "--test" in sys.argv else main()
