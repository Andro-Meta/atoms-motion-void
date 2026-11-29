"""Data for the wiki's explore features -> research/wiki/explore.js (window.EXPLORE), bundled next to data.js.
  scripts:  every script paragraph, for instant search and play links: {episode id: [[seconds, text], ...]}
  sayings:  Sherwin-isms, the A-Z "sayings" (invented terms and phrases) with meaning and every place they're said
  map:      the places of Lemon on the storybook map, positioned from what the stories say (not to scale)
usage: python research/explore_data.py   (bundle_wiki.py copies explore.js into the app)"""
import glob, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))

def wiki_ep(key):
    """'AMV09', 'amv_9', 'amv_oldnumber8' -> the wiki's episode id ('amv-9', 'amv-oldnumber8')."""
    m = re.match(r"(?:AMV|amv[_-])0*(\d+)$", key)
    return "amv-%s" % m.group(1) if m else "amv-" + re.sub(r"^amv[_-]", "", key)

N = lambda t: re.sub(r"[^a-z0-9 ]", " ", t.lower())

# What the shows say about where places are (see the wiki pages), as checks on the Lemon pins.
# (place, relation, other, limit): "W of" = left of the other by at least `limit`; "near" = within `limit` px of a point or of the river.
RIVER = [(-40, 470), (80, 455), (170, 498), (260, 512), (420, 516), (500, 500), (610, 478), (680, 505), (800, 556), (880, 556), (980, 550), (1040, 566)]
CLUES = [
    # the City (AMV 4-24)
    ("the-pontiac-vindago-theatre", "N of", "gresham-park", 60),       # the theatre stands across from Gresham Park
    ("the-pontiac-vindago-theatre", "near", "gresham-park", 220),
    ("the-william-pines", "S of", "gresham-park", 60),              # the park lies between the theatre and his rooming house
    ("claridge-house", "near", "windsor-street", 160),              # Claridge House is 70 Windsor Street
    ("bransons-office", "E of", "the-pontiac-vindago-theatre", 200), # near the boardwalk, on the river side
    ("lake-regent", "W of", "the-pontiac-vindago-theatre", 250),     # outside the city
    # Washington Street (AMV 44-45)
    ("the-forbidden-woods", "N of", "washington-street", 150),      # beyond the creek behind the house (AMV 44): the back of the street is up
    ("the-secret-tree-in-the-pond", "W of", "washington-street", 150), # in the woods behind the school, to the west
    ("the-antioch-house", "near", "washington-street", 300),        # in the boyhood neighbourhood
    ("the-promontory", "W of", "sherwins-shed", 15),          # AMV 8: about 100 yards west of the cabin
    ("the-promontory", "near", "sherwins-shed", 60),
    ("the-eastern-field", "E of", "sherwins-shed", 15),       # AMV 32: the twenty-acre field to the east
    ("the-cave", "W of", "marked-mountain", 40),              # AMV 51: on the mountain's western slopes
    ("the-cave", "near", "marked-mountain", 160),
    ("sherwins-shed", "near", "marked-mountain", 90),         # the cabin is on the mountain, above the town
    ("sherwins-shed", "N of", "the-town-square", 120),
    ("paradox-mountain", "W of", "the-town-square", 300),     # AMV 48: in the western sky, seen from downtown
    ("mrs-ladys-farm", "W of", "the-town-square", 250),       # AMV 52: the western meadows
    ("minishing-lake", "N of", "the-town-square", 250),       # at the northern edge
    ("the-crutch-mill", "river", None, 25),                   # by the river, outside town
    ("the-crutch-mill", "W of", "the-town-square", 200),
    ("the-trestle", "river", None, 18),                       # the railway's crossing of the river
    ("lemon-falls", "near", "rammage-road", 60),              # heard behind the house at the end of Rammage Road
    ("lemon-train-depot", "near", "the-trestle", 160),        # AMV 34: set out beyond a lower rusty trestle, by the river
    ("lemon-park", "near", "lemon-cafe", 90),                 # AMV 35: the cafe at the downward spill of Lemon Street, by the park
    ("lemon-park", "near", "the-lemon-barbershop", 120),      # AMV 35: the barber shop at the edge of the rotary
]

def check_clues(pins):
    """[] if every Lemon pin fits what the shows say; else one line per broken clue."""
    def river_d(x, y):
        best = 1e9
        for (ax, ay), (bx, by) in zip(RIVER, RIVER[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / float(dx * dx + dy * dy)))
            best = min(best, ((ax + t * dx - x) ** 2 + (ay + t * dy - y) ** 2) ** .5)
        return best
    bad = []
    for a, rel, b, lim in CLUES:
        ax, ay = pins[a]
        if rel == "river":
            if river_d(ax, ay) > lim: bad.append("%s is %.0f px from the river (want <= %d)" % (a, river_d(ax, ay), lim))
            continue
        bx, by = pins[b]
        ok = {"W of": ax <= bx - lim, "E of": ax >= bx + lim, "N of": ay <= by - lim, "S of": ay >= by + lim,
              "near": ((ax - bx) ** 2 + (ay - by) ** 2) ** .5 <= lim}[rel]
        if not ok: bad.append("%s should be %s %s (%s)" % (a, rel, b, lim))
    return bad


def secs(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]

# x, y on a 1000 x 760 sheet, north up. Each position follows what the pages say about the place (see their summaries).
MAP = [
    ("marked-mountain", 255, 150), ("sherwins-shed", 302, 210), ("the-promontory", 266, 220), ("the-eastern-field", 352, 206),
    ("the-petipan-field", 380, 250), ("the-cave", 152, 222), ("valley-transit-tunnel", 420, 300), ("the-bald-ridge", 455, 235),
    ("maccaw-meadows", 405, 340), ("the-dunns-farmhouse", 520, 290), ("minishing-lake", 700, 80), ("paradox-mountain", 96, 372),
    ("mrs-ladys-farm", 189, 412), ("antigone-hall", 500, 345), ("barnaby-james-book-store", 530, 372), ("the-lemon-barbershop", 548, 410),
    ("lemon-park", 650, 418), ("the-town-square", 812, 404), ("lemon-post-office", 767, 420), ("old-town-hall", 628, 386),
    ("lemon-library", 656, 596), ("lemon-cafe", 588, 456), ("the-territot", 455, 410), ("the-food-hangar", 410, 455),
    ("lemon-train-depot", 956, 612), ("the-trestle", 838, 546), ("the-crutch-mill", 252, 494), ("grassell-family-field", 370, 570),
    ("allen-woods", 320, 640), ("rammage-road", 858, 624), ("lemon-falls", 900, 612), ("the-blue-house-on-the-hill", 775, 300),
    ("glister-hall", 905, 300), ("goose-hollow", 115, 650), ("bradleton-fair", 955, 455),
]

# kind (pin colour and icon, filter) and rank (1 = always labelled, 2 = from a little zoom, 3 = when zoomed in)
KIND = {
    "marked-mountain": ("nature", 4), "sherwins-shed": ("home", 1), "the-promontory": ("nature", 3), "the-eastern-field": ("nature", 3),
    "the-petipan-field": ("nature", 3), "the-cave": ("nature", 2), "valley-transit-tunnel": ("outskirts", 2), "the-bald-ridge": ("nature", 3),
    "maccaw-meadows": ("farm", 2), "the-dunns-farmhouse": ("farm", 3), "minishing-lake": ("water", 2), "paradox-mountain": ("nature", 2),
    "mrs-ladys-farm": ("farm", 2), "antigone-hall": ("town", 3), "barnaby-james-book-store": ("town", 3), "the-lemon-barbershop": ("town", 2),
    "lemon-park": ("town", 1), "the-town-square": ("town", 2), "lemon-post-office": ("town", 3), "old-town-hall": ("town", 2),
    "lemon-library": ("town", 1), "lemon-cafe": ("town", 1), "the-territot": ("town", 3), "the-food-hangar": ("town", 3),
    "lemon-train-depot": ("town", 2), "the-trestle": ("outskirts", 2), "the-crutch-mill": ("outskirts", 1), "grassell-family-field": ("farm", 3),
    "allen-woods": ("nature", 2), "rammage-road": ("outskirts", 3), "lemon-falls": ("water", 3), "the-blue-house-on-the-hill": ("outskirts", 2),
    "glister-hall": ("outskirts", 2), "goose-hollow": ("outskirts", 3), "bradleton-fair": ("outskirts", 2),
}

# More of Lemon: (id, x, y, kind, rank) on the same sheet, placed from each page's summary
LEMON_MORE = [
    ("sherwins-snack-park", 247, 278, "water", 3), ("the-bridle-path", 395, 268, "nature", 3), ("the-old-dunn-homestead", 498, 252, "farm", 3),
    ("the-mensen-fields", 440, 600, "farm", 3), ("the-moonshiners-cabin", 772, 100, "home", 3), ("the-artisans-cooperative", 760, 450, "town", 3),
    ("the-local-high-school", 930, 416, "town", 3), ("sherwin-lane", 585, 345, "town", 3), ("the-rock-by-the-birch-stand", 356, 284, "nature", 3),
    ("the-abandoned-trailer", 650, 196, "outskirts", 3), ("the-linney", 269, 315, "water", 3), ("ancient-orange", 245, 605, "nature", 3),
    ("beasley-orchard", 545, 592, "farm", 3),
]
# places inside another place: not pinned; they show in that place's card, and their own card says where they are
INSIDE = {
    "the-cottis": "the-crutch-mill", "the-underground-post-office": "the-crutch-mill", "the-gatekeepers-cabin": "goose-hollow",
    "butlers-shack": "glister-hall", "the-dry-river": "the-trestle", "the-dunn-family-cemetery": "the-old-dunn-homestead",
    "the-storybook-stairs": "westbrook", "the-buttercup-inn": "candy-lemon-district", "sangre-di-cristo": "south-dakota-badlands",
    "the-snack-rink": "hargrove-boarding-house", "lizzy-queelfights-boarding-house": "the-strand-theatre",
}
def lonlat(lon, lat): return round((lon + 180) / 360 * 1000), round((100 - lat) / 180 * 560)   # = research/map_world.ll: lat 100 (past the top of the world) to 80 S
WORLD = [   # (id, lon, lat, kind, rank, note)
    ("the-strand-theatre", -122.7, 45.5, "town", 2, "Portland, Oregon, where he played King Lear. (He also played Lincoln at a Strand in Philadelphia.)"),
    ("hargrove-boarding-house", -75.7, 45.4, "home", 2, "Ottawa, where Sherwin lived in his forties."),
    ("south-dakota-badlands", -102.5, 43.8, "nature", 1, ""),
    ("santa-ana-depot", -117.9, 33.7, "outskirts", 3, "A desert station; the show doesn't say exactly where. Placed by its name."),
    ("the-castle-in-liechtenstein", 9.55, 47.15, "home", 2, "Mr. Grave's castle, though Sherwin is held there inside Grave's own mind."),
    ("rudolf-island", 58.0, 81.8, "ice", 2, "Franz Josef Land, at the edge of the Arctic ice shelf."), ("fort-alert", -62.3, 82.5, "ice", 2, ""),
    ("westbrook", -70, 93, "ice", 1, "Somewhere past the top of the world. In AMV 22 Mr. Grave says Antarctic instead; see the dotted pin."),
    ("barnabys-island", -150, -12, "nature", 3, "Somewhere in the Pacific; the show doesn't say where."),
]
REGIONS = {"world": [("lemon", -71.6, 44.0, "Lemon, New Hampshire"), ("city", -75.2, 39.95, "The City"), ("north", -45, 88, "The Far North")]}
GLOBE_LAT = {"westbrook": 88.3}   # on the atlas's globe 'past the top of the world' is the pole (research/map_world.py GLOBE_WB)
GHOSTS = {"world": [("westbrook", 20, -78, "Or here? In AMV 22 Mr. Grave says he's going to an outpost in the Antarctic. Everything else in the show points north; it may be a slip, or one of Grave's lies.")]}
CITY = [   # 1000 x 700: Windsor Street across the middle, the river and boardwalk on the right
    ("windsor-street", 120, 330, "town", 1), ("claridge-house", 240, 312, "home", 2), ("the-white-cliffs", 700, 312, "home", 1),
    ("the-pontiac-vindago-theatre", 500, 290, "town", 1), ("gresham-park", 500, 450, "nature", 1), ("the-william-pines", 500, 590, "home", 1),
    ("183-hollowing", 330, 625, "home", 3), ("the-alley", 300, 455, "town", 2), ("bransons-office", 815, 215, "town", 2),
    ("st-james-hospital", 150, 520, "town", 2), ("lake-regent", 115, 110, "water", 1),   # (no Palisades: it is in Philadelphia, AMV 4, not this city)
]
BOYHOOD = [   # 1000 x 700, as research/map_stamped.py draws it: the woods beyond the creek behind the houses (top), Washington Street, the school and its pond to the west, Elm Street and the Antioch house
    ("washington-street", 480, 452, "home", 1), ("the-antioch-house", 704, 608, "home", 1), ("the-forbidden-woods", 500, 220, "nature", 1),
    ("the-secret-tree-in-the-pond", 196, 652, "water", 1),
]
NORTH = [   # 1000 x 760, a true polar view (17 px a degree, 45 W down): Alert on Ellesmere's tip, Greenland across Nares Strait, Svalbard and Franz Josef Land to the right
    ("fort-alert", 508, 464, "ice", 1), ("westbrook", 640, 185, "ice", 1), ("the-fishing-shack", 592, 232, "ice", 2), ("rudolf-island", 743, 257, "ice", 1),
]
ELSEWHERE = [   # 1000 x 760: the places inside the stories Sherwin tells and the dreams he has; islands in a made-up sea
    ("candy-lemon-district", 250, 250, "town", 1), ("rodericks-neck", 110, 345, "water", 2), ("goodwin-ghostberry", 115, 140, "outskirts", 2),
    ("the-numbers-station", 745, 200, "home", 1), ("the-islet-of-six-trees", 640, 255, "nature", 2), ("trash-island", 560, 430, "outskirts", 1),
    ("old-ironsides", 905, 85, "outskirts", 1), ("the-admirals-lounge", 735, 70, "town", 2), ("barnabys-island", 880, 590, "nature", 2),
    ("the-two-bit", 170, 560, "town", 2), ("the-starlight-express-station", 300, 640, "farm", 2), ("the-railroad-shack", 95, 650, "outskirts", 2),
    ("road-lane", 360, 545, "farm", 3), ("the-farm", 225, 700, "farm", 3), ("nathans-oak", 485, 625, "nature", 2), ("the-docks", 650, 640, "water", 2),
    ("cansuttle-court", 430, 120, "home", 2),
]
ATLAS = [
    ("world", "The world", "Where the stories reach", "Lemon is a small town, but Sherwin's life and stories travel: a polar outpost, a castle, the Badlands, the theatres he played.", 1000, 560),
    ("lemon", "Lemon & Marked Mountain", "Home", "The town below Marked Mountain, as Sherwin describes it from his cabin.", 1000, 760),
    ("city", "The City", "The First Account", "The unnamed city where a young actor rents rooms, takes the Stalwarts' money and walks home through Gresham Park.", 1000, 700),
    ("north", "The Far North", "The Exponent of Westbrook", "Fort Alert, the sea ice and the station at the top of the world.", 1000, 760),
    ("boyhood", "Washington Street", "Sherwin's boyhood", "The street he grew up on, the gothic house down the road and the woods his mother said went on forever.", 1000, 700),
    ("elsewhere", "Elsewhere", "Inside the stories", "Places from the stories Sherwin reads, the dreams he has and the tales other people tell him.", 1000, 760),
]

def main():
    out = {"scripts": {}, "sayings": [], "map": []}
    for f in sorted(glob.glob(os.path.join(HERE, "..", "assets", "scripts", "*.txt"))):
        ep = wiki_ep(os.path.basename(f)[:-4])
        rows = []
        for line in open(f, encoding="utf-8").read().split("\n"):
            m = re.match(r"^(\d+)\t(.+)$", line)
            if m: rows.append([int(m.group(1)), m.group(2)])
        out["scripts"][ep] = rows
    fp = os.path.join(HERE, "sayings_times.json"); fixed = json.load(open(fp)) if os.path.exists(fp) else {}
    pages = {p["id"]: p for p in json.load(open(os.path.join(HERE, "wiki", "data.json"), encoding="utf-8"))["pages"]}
    for e in json.load(open(os.path.join(HERE, "entities_index.json"), encoding="utf-8")):
        if e["type"] != "concept": continue
        said = sorted(([wiki_ep(k), secs(t)] for k, ts in e["eps"].items() for t in ts), key=lambda x: (x[0], x[1]))
        note = re.sub(r"^[^:]+:\s*", "", e["notes"][0]) if e.get("notes") else ""
        first = wiki_ep(sorted(e["eps"])[0]) if e["eps"] else None
        # literal: the phrase itself is in the script paragraph at that moment (else it's where the idea comes up)
        key = [w for w in N(e["name"]).split() if len(w) > 3][:3] or N(e["name"]).split()[:2]
        heard = lambda ep, t: all(k in " ".join(N(x) for st, x in out["scripts"].get(ep, []) if t - 40 <= st <= t + 5) for k in key)
        lit = [s for s in said if heard(*s)]
        lit = [[ep, fixed.get("%s|%s" % (ep, t), t)] for ep, t in lit]   # moved to where the phrase is heard (sayings_times.py)
        out["sayings"].append({"name": e["name"], "meaning": note, "said": (lit or said)[:8], "literal": bool(lit), "first": first, "page": e.get("page")})
    places = {"lemon": [(p, x, y) + KIND.get(p, ("town", 3)) for p, x, y in MAP] + LEMON_MORE, "city": CITY, "boyhood": BOYHOOD, "north": NORTH,
              "elsewhere": ELSEWHERE, "world": [(p,) + lonlat(lo, la) + (k, r) for p, lo, la, k, r, _ in WORLD]}
    notes = {p: n for p, lo, la, k, r, n in WORLD if n}
    pins = {pid: (x, y) for pid, x, y in MAP}
    pins.update({pid: (x, y) for pid, x, y, _k, _r in LEMON_MORE})
    pins.update({pid: (x, y) for pid, x, y, _k, _r in CITY + BOYHOOD})
    bad = check_clues(pins)
    print("map clues: %s" % ("all %d fit" % len(CLUES) if not bad else "%d broken:\n  " % len(bad) + "\n  ".join(bad)))
    out["atlas"] = []
    for mid, title, eyebrow, blurb, w, h in ATLAS:
        ps = [{"id": p, "x": x, "y": y, "kind": k, "rank": r} for p, x, y, k, r in places[mid]]
        for p in ps:
            assert p["id"] in pages, p["id"]
            if mid == "world" and p["id"] in notes: p["note"] = notes[p["id"]]
            if mid == "world": p["lon"], p["lat"] = next((lo, GLOBE_LAT.get(p["id"], la)) for i, lo, la, *_ in WORLD if i == p["id"])
        m = {"id": mid, "title": title, "eyebrow": eyebrow, "blurb": blurb, "w": w, "h": h, "places": ps}
        m["regions"] = [{"map": r, "x": lonlat(lo, la)[0], "y": lonlat(lo, la)[1], "label": l} for r, lo, la, l in REGIONS.get(mid, [])]
        m["ghosts"] = [{"id": g, "x": lonlat(lo, la)[0], "y": lonlat(lo, la)[1], "lon": lo, "lat": la, "note": n} for g, lo, la, n in GHOSTS.get(mid, [])]
        out["atlas"].append(m)
    for c, par in INSIDE.items(): assert c in pages and par in pages, (c, par)
    out["inside"] = INSIDE
    # story beats (research/beats/batch*.json, written from the episode write-ups): {episode: [{t, text with [[page|name]] links}]}
    out["beats"] = {}
    for f in sorted(glob.glob(os.path.join(HERE, "beats", "batch*.json"))):
        for ep, bs in json.load(open(f, encoding="utf-8")).items():
            for b in bs:
                for pid in re.findall(r"\[\[([^\]|]+)", b["text"]): assert pid in pages, (f, ep, pid)
            # each beat lists every page it is about: its links, plus pages linked elsewhere in the episode's beats and named here
            linked = {}
            for b in bs:
                for pid, shown in re.findall(r"\[\[([^\]|]+)\|?([^\]]*)\]\]", b["text"]):
                    names = {shown or pages[pid]["name"], pages[pid]["name"]}
                    linked.setdefault(pid, set()).update(n for n in names | {w for n in names for w in n.split() if len(w) > 3 and w[0].isupper() and w not in ("The", "Sherwin's")} if n)
            for b in bs:
                plain = re.sub(r"\[\[[^\]]+\]\]", " ", b["text"])
                b["p"] = sorted({pid for pid in re.findall(r"\[\[([^\]|]+)", b["text"])} | {pid for pid, ns in linked.items() if any(re.search(r"\b" + re.escape(n) + r"\b", plain) for n in ns)})
            out["beats"][ep] = bs
    pinned = {p["id"] for m in out["atlas"] for p in m["places"]} | set(INSIDE)
    out["map"] = out["atlas"][1]["places"]   # the Lemon sheet
    # the living map: for each episode, [second, place] each time a place on a map is named (a place inside another counts as it)
    on_map = {p["id"] for m in out["atlas"] for p in m["places"]}
    names = []
    for pid, pg in pages.items():
        if pg.get("type") != "place": continue
        where = pid if pid in on_map else INSIDE.get(pid)
        if where not in on_map: continue
        for n in [pg.get("name", "")] + list(pg.get("aka") or []):
            n = re.sub(r"^(the|The) ", "", (n or "").strip().strip('"'))
            if len(n) >= 4 and n[0].isupper() and n not in ("Lemon", "City", "North", "Home", "Main") and "Atoms" not in n and not n[0].isdigit(): names.append((n, where))   # (the show's own title is not a place)
    names.sort(key=lambda x: -len(x[0]))
    rx = re.compile(r"(?<![\w'])(" + "|".join(re.escape(n) for n, _ in names) + r")(?![\w])") if names else None
    where_of = {n: w for n, w in reversed(names)}
    out["follow"] = {}
    # everyday names ("the trestle", "the post office") count only in episodes the place's own page says it's in
    local = {}
    for pid, pg in pages.items():
        if pg.get("type") != "place": continue
        where = pid if pid in on_map else INSIDE.get(pid)
        if where not in on_map: continue
        for n in [pg.get("name", "")] + list(pg.get("aka") or []):
            n = (n or "").strip().strip('"')
            for v in {n, re.sub(r"^(the|The) ", "", n)}:   # "the barber shop" is also said "the local barber shop"
                if len(v) >= 6 and not v[0].isdigit() and "Atoms" not in v:
                    for e in pg.get("episodes") or []: local.setdefault(e.replace("_", "-"), []).append((v, where))
    for ep, rows in out["scripts"].items():
        if "unputdownable" in ep or rx is None: continue   # its places are its own, not on these maps
        ln = sorted(local.get(ep, []), key=lambda x: -len(x[0]))
        lrx = re.compile(r"(?<![\w'])(" + "|".join(re.escape(n) for n, _ in ln) + r")(?![\w])", re.I) if ln else None
        lwhere = {n.lower(): w for n, w in reversed(ln)}
        seq = []
        for t, text in rows:
            if text.startswith("\u266a"): continue
            hits = [(m.start(), where_of[m.group(1)]) for m in rx.finditer(text)]
            if lrx: hits += [(m.start(), lwhere[m.group(1).lower()]) for m in lrx.finditer(text)]
            for _, w in sorted(hits):
                if not seq or seq[-1][1] != w: seq.append([t, w])
        if seq: out["follow"][ep] = seq
    left = sorted(p for p in pages if pages[p].get("type") == "place" and p not in pinned and p not in ("lemon", "main-street", "lemon-river"))
    print("places not on any map:", left or "none")
    js = "window.EXPLORE = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"
    open(os.path.join(HERE, "wiki", "explore.js"), "w", encoding="utf-8").write(js)
    print("explore.js: %d KB, %d episodes' scripts, %d sayings, %d map pins" % (len(js.encode()) // 1024, len(out["scripts"]), len(out["sayings"]), sum(len(m["places"]) for m in out["atlas"])))

if __name__ == "__main__":
    assert wiki_ep("AMV09") == "amv-9" and wiki_ep("amv_30") == "amv-30" and wiki_ep("amv_oldnumber8") == "amv-oldnumber8" and secs("1:02:03") == 3723
    main()
