"""The World map, redrawn: real coastlines (Natural Earth 1:110m land, public domain) inked in Muse's hand, the Arctic ice
shelf along the top with Westbrook's wall of ice past the top of the world, and Muse's own drawings for the landmarks.
Refuses to save if a story check fails. The atlas places world pins with the same projection (ll) through
explore_data.lonlat, so pins and drawing always agree.
usage: python research/map_world.py   -> redesign-brief/maps-composed/map-world.png (+ .pins.json)"""
import json, math, os, random, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import map_stamps as MS
from map_compose import parchment, Wash, Pen, K, APP
from map_stamped import X, put, dashes, inside, PAPERC

FACTS = """Westbrook: past the top of the world, about 500 miles north-by-northwest of Fort Alert over the frozen Arctic
Sea; a 200-ft wall of ice with a white iron stairwell to its door; the fishing shack on the ice in front of it (AMV 9, 23).
Fort Alert: the northern tip of Ellesmere Island (AMV 9).
Rudolf Island: Franz Josef Land, on the edge of the permanent ice shelf, where open sea meets hard ice (AMV 23).
The Strand: Portland, Oregon (King Lear). The Hargrove boarding house: Ottawa. The Badlands: South Dakota.
Mr. Grave's castle: Liechtenstein. Barnaby's island: somewhere in the Pacific. Santa Ana depot: placed by its name."""
NE_LAND = os.path.join(APP, "..", "redesign-brief", "naturalearth", "ne_110m_land.geojson")
WW, WH, TOP, BOT = 1000, 560, 100, -80   # lat 100 (a band 'past the top of the world') down to 80 S
LANDC = (213, 191, 150, 255)   # the land as it comes out on the paper (measured), for drawings that must hide what is behind


def ll(lon, lat): return ((lon + 180) / 360 * WW, (TOP - lat) / (TOP - BOT) * WH)


PLACES = {"the-strand-theatre": (-122.7, 45.5), "hargrove-boarding-house": (-75.7, 45.4), "south-dakota-badlands": (-102.5, 43.8),
          "santa-ana-depot": (-117.9, 33.7), "the-castle-in-liechtenstein": (9.55, 47.15), "rudolf-island": (58.0, 81.8),
          "fort-alert": (-62.3, 82.5), "westbrook": (-70.0, 93.0), "barnabys-island": (-150.0, -12.0)}


def ice_edge_lat(lon):   # the permanent shelf's edge, ~80 N and wavering; Rudolf Island (58 E) right on it
    base = 80.6 + 1.6 * math.sin(math.radians(lon * 3 + 40)) + .9 * math.sin(math.radians(lon * 7))
    return base + 1.4 * math.exp(-((lon - 58) / 22) ** 2)   # bends up to meet Franz Josef Land


def south_edge_lat(lon):   # the pack ice off Antarctica, ~76 S: the map's bottom is ice, as its top is, so the wrapped world joins
    return -76.0 + 1.2 * math.sin(math.radians(lon * 4 + 10)) + .7 * math.sin(math.radians(lon * 9))


def mesa(p, x, y, w, h):
    """a flat-topped, banded butte (the Badlands)"""
    pts = [(x, y), (x + w * .14, y - h * .5), (x + w * .24, y - h), (x + w * .72, y - h * .96), (x + w * .84, y - h * .45), (x + w, y)]
    p.d.polygon([(X(a) * 4, X(b) * 4) for a, b in pts], fill=LANDC)
    p.line([(X(a), X(b)) for a, b in pts], 1.3, .5)
    for k in range(1, 3):   # its bands
        yy = y - h * k / 3.2; p.line([(X(x + w * (.22 - k * .04)), X(yy)), (X(x + w * (.76 + k * .04)), X(yy + .4))], .7, .4)
    for k in range(4):      # the shaded flank
        xx = x + w * (.74 + k * .06); p.line([(X(xx), X(y - h * (.5 - k * .1))), (X(xx + w * .05), X(y))], .6, .2)


GLOBE_WB, GLOBE_SHACK = (-70.0, 88.3), (-74.0, 87.6)   # on the globe, 'past the top of the world' is the pole itself


def westbrook_wall(p, wx, wy):
    """Westbrook: the wall of ice past the top of the world, its stairwell and door (AMV 9); returns its door"""
    r2 = random.Random(31); x0, x1, base = wx - 70, wx + 70, wy + 4
    top, x = [], x0
    while x <= x1: top.append((x, base - 11 - r2.uniform(0, 7) - 3 * math.sin((x - x0) / (x1 - x0) * math.pi))); x += r2.uniform(3, 7)
    back = [(a + 5, b - 5) for a, b in top]
    S4 = lambda pts: [(X(a) * 4, X(b) * 4) for a, b in pts]
    p.d.polygon(S4(top + back[::-1]), fill=(250, 252, 253, 255)); p.d.polygon(S4(top + [(x1 + 6, base), (x0 - 5, base)]), fill=(226, 235, 242, 255))
    p.line([(X(a), X(b)) for a, b in back], 1.2, .5); p.line([(X(a), X(b)) for a, b in top], 1.8, .4)
    p.line([(X(x0 - 4), X(base + .5)), (X(x1 + 4), X(base - .5))], 1.4, 1.2)
    p.line([(X(x0), X(top[0][1])), (X(x0 - 5), X(base))], 1.2, .8); p.line([(X(x1), X(top[-1][1])), (X(x1 + 6), X(base))], 1.2, .8)
    for k in range(40):   # snow drifting against its foot
        x = r2.uniform(x0 - 3, x1 + 4); p.line([(X(x), X(base + .3)), (X(x + 3), X(base - .8)), (X(x + 6), X(base + .3))], .6, .2)
    for _ in range(90):
        x = r2.uniform(x0 + 2, x1 - 2)
        if abs(x - wx) < 6: continue
        yt = next((b for a, b in top if a >= x), base - 12)
        p.line([(X(x), X(yt + 1.5)), (X(x), X(min(base - .5, yt + r2.uniform(2, 9))))], .7, .2)
    st = [(wx, base), (wx + 4, base - 3), (wx - 3, base - 6), (wx + 4, base - 9)]
    for dx in (0, 1.2): p.line([(X(a + dx), X(b)) for a, b in st], 1.1, .1)
    p.d.rectangle((X(wx + 3) * 4, X(base - 11.5) * 4, X(wx + 6) * 4, X(base - 8.5) * 4), fill=(70, 50, 38, 255))
    return (wx + 4, base - 8)


def badlands(p, bx, by):
    for dx, dy, w, h in sorted(((-12, 2, 9, 5), (-3, 3, 12, 7), (8, 2, 8, 4), (-8, 7, 9, 4), (4, 8, 10, 5)), key=lambda m: m[1]):   # back to front
        mesa(p, bx + dx, by + dy, w, h)


def world(globe=False):
    """the flat world (lat 100 to 80 S); globe=True: the texture for the atlas's globe, an equirectangular 90 N to
    90 S (1000 x 500) without the landmark drawings, which the globe stands upright on top instead (sprites())"""
    global WH, TOP, BOT
    WH, TOP, BOT = (500, 90, -90) if globe else (560, 100, -80)
    land, ant = [], []   # ant: Antarctica, an ice sheet, washed and whitened as ice
    for f in json.load(open(NE_LAND, encoding="utf-8"))["features"]:
        g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            (ant if min(la for lo, la in poly[0]) < -60 else land).append([ll(lo, la) for lo, la in poly[0]])
    mask = Image.new("L", (WW, WH), 0); md = ImageDraw.Draw(mask)
    for poly in land + ant: md.polygon(poly, fill=255)
    on_land = lambda x, y: 0 <= x < WW and 0 <= y < WH and mask.getpixel((int(x), int(y))) > 0
    ice = [(-2, -2)] + [ll(lo, ice_edge_lat(lo)) for lo in range(-180, 181, 3)] + [(WW + 2, -2)]
    sice = [(-2, WH + 2)] + [ll(lo, south_edge_lat(lo)) for lo in range(-180, 181, 3)] + [(WW + 2, WH + 2)]
    in_ice = lambda x, y: inside(ice, x, y) or inside(sice, x, y) or any(inside(a, x, y) for a in ant)
    on_ice = lambda x, y: inside(ice, x, y) and not on_land(x, y)
    U = {k: ll(*v) for k, v in PLACES.items()}
    shack = ll(-74.0, 90.6)
    if globe: U["westbrook"], shack = ll(*GLOBE_WB), ll(*GLOBE_SHACK)
    fx, fy = U["fort-alert"]
    if not on_land(fx, fy):   # Natural Earth's 110m Ellesmere is coarse: the fort stands on its nearest land
        fx, fy = min(((x, y) for x in range(int(fx) - 30, int(fx) + 30) for y in range(int(fy) - 4, int(fy) + 30) if on_land(x, y)),
                     key=lambda q: math.hypot(q[0] - fx, q[1] - fy))
        U["fort-alert"] = (fx, fy)
    world.fort = U["fort-alert"]
    # the story checks
    assert on_land(*U["fort-alert"]), "Fort Alert on Ellesmere"
    wx, wy = U["westbrook"]
    assert wy < fy and (globe or -40 < math.degrees(math.atan2(wx - fx, fy - wy)) < 5), "Westbrook north(-by-northwest) of Fort Alert"
    assert shack[1] > wy and not on_land(*shack), "the shack on the ice in front of the wall"
    rx, ry = U["rudolf-island"]
    assert abs(ry - ll(58.0, ice_edge_lat(58.0))[1]) < 4, "Rudolf Island on the ice edge"
    for k in ("the-strand-theatre", "hargrove-boarding-house", "south-dakota-badlands", "the-castle-in-liechtenstein", "santa-ana-depot"):
        assert on_land(*U[k]), k + " on land"
    assert not on_land(*U["barnabys-island"]), "Barnaby's island out in the Pacific"

    paper = parchment(WW * K, WH * K, 41, tile=True)   # no rim: the atlas lays copies side by side and stacked
    wash = Wash(WW * K, WH * K)
    for poly in [ice, sice] + ant: wash.poly(poly, (236, 243, 248))
    for poly in land: wash.poly(poly, (240, 229, 205))
    paper = wash.onto(paper, 6).convert("RGBA")
    im_ = Image.new("L", paper.size, 0); d_ = ImageDraw.Draw(im_)
    for poly in [ice, sice]: d_.polygon([(X(a), X(b)) for a, b in poly], fill=205)
    for poly in land: d_.polygon([(X(a), X(b)) for a, b in poly], fill=0)
    for poly in ant: d_.polygon([(X(a), X(b)) for a, b in poly], fill=205)
    from PIL import ImageFilter as _F
    white = Image.new("RGBA", paper.size, (244, 248, 251, 255)); white.putalpha(im_.filter(_F.GaussianBlur(6)))
    paper.alpha_composite(white)
    p = Pen(WW * K, WH * K, seed=44); r = random.Random(7)
    ey = ll(0, 80.6)[1] if globe else 60   # about where the ice shelf's edge is
    # the open sea: little wave marks, scattered
    for _ in range(420):
        x, y = r.uniform(8, WW - 20), r.uniform(ey, WH - 12)
        if any(on_land(x + dx, y + dy) or in_ice(x + dx, y + dy) for dx in (-6, 0, 8, 16) for dy in (-5, 0, 5)): continue
        s = r.uniform(5, 8); p.line([(X(x), X(y)), (X(x + s * .5), X(y - s * .3)), (X(x + s), X(y)), (X(x + s * 1.5), X(y - s * .3)), (X(x + s * 2), X(y))], 1.1, .2)
    # the ice shelf: its broken edge, cracks
    edge = ice[1:-1]
    p.line([(X(a), X(b)) for a, b in edge], 1.8, 1.8)
    for (ax, ay), (bx, by) in zip(edge, edge[1:]):
        if not on_land(ax, ay + 2): p.line([(X(ax), X(ay)), (X(ax + 2), X(ay + 2.5)), (X(ax + 4), X(ay + 1))], .9, .3)
    for _ in range(70):
        x, y = r.uniform(5, WW - 5), r.uniform(ey / 2, ey)
        if not on_ice(x, y): continue
        a = r.uniform(0, math.pi); q = [(x, y)]
        for k in range(2): a += r.uniform(-.6, .6); L = r.uniform(3, 6); x += math.cos(a) * L; y += math.sin(a) * L * .4; q.append((x, y))
        if all(on_ice(u, v) for u, v in q): p.line([(X(u), X(v)) for u, v in q], .7, .1)
    for _ in range(90):   # low drifts on the shelf
        x, y = r.uniform(5, WW - 20), r.uniform(8 * ey / 60, ey - 2)
        if all(on_ice(x + d, y) for d in (0, 8)): p.line([(X(x), X(y)), (X(x + 4), X(y - .8)), (X(x + 9), X(y))], .7, .2)
    # the southern pack ice: its broken edge, and drifts like the north's, so the two ends of the map read alike
    sedge, run = sice[1:-1], []
    for q in sedge + [None]:   # only where it meets open sea: over Antarctica itself the coast is the edge
        if q and not on_land(*q): run.append(q); continue
        if len(run) > 1: p.line([(X(a), X(b)) for a, b in run], 1.8, 1.8)
        run = []
    for (ax, ay), (bx, by) in zip(sedge, sedge[1:]):
        if on_land(ax, ay): continue
        if not in_ice(ax, ay - 2): p.line([(X(ax), X(ay)), (X(ax + 2), X(ay - 2.5)), (X(ax + 4), X(ay - 1))], .9, .3)
    for _ in range(60):
        x, y = r.uniform(5, WW - 20), r.uniform(WH - 40, WH - 4)
        if all(in_ice(x + d, y) for d in (0, 8)): p.line([(X(x), X(y)), (X(x + 4), X(y - .8)), (X(x + 9), X(y))], .7, .2)
    # the coasts: an inked line, short hatching seaward
    edge_seg = lambda a, b: (a[0] <= .5 and b[0] <= .5) or (a[0] >= WW - .5 and b[0] >= WW - .5) or (a[1] >= WH and b[1] >= WH)
    for poly in land + ant:
        if len(poly) < 4: continue
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2
        if area < 1.5: continue
        ring = poly + [poly[0]]   # the dateline and the bottom edge are cuts in the paper, not coasts: no ink along them
        run = []
        for a, b in zip(ring, ring[1:]):
            if edge_seg(a, b):
                if len(run) > 1: p.line([(X(u), X(v)) for u, v in run], 1.7, .9)
                run = []
            else: run = run or [a]; run.append(b)
        if len(run) > 1: p.line([(X(u), X(v)) for u, v in run], 1.7, .9)
        for (ax, ay), (bx, by) in zip(poly, poly[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L == 0 or edge_seg((ax, ay), (bx, by)): continue
            n = max(1, int(L / 4))
            for k in range(n):
                if r.random() < .45: continue
                t = (k + .5) / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                nx, ny = -(by - ay) / L, (bx - ax) / L
                if on_land(x + nx * 2, y + ny * 2): nx, ny = -nx, -ny
                if in_ice(x + nx * 2, y + ny * 2) or on_land(x + nx * 3, y + ny * 3): continue
                p.line([(X(x + nx), X(y + ny)), (X(x + nx * 3.4), X(y + ny * 3.4))], .8, .1)
    if not globe: U["westbrook"] = westbrook_wall(p, wx, wy)
    # the routes: Sherwin's jeep-ski north from the fort; Grave across the shelf from Rudolf Island
    dashes(p, [U["fort-alert"], (fx + 2, fy - 14), shack], 1.6)
    dashes(p, [(rx - 6, ry - 1), (rx - 120, ry - 18), (rx - 260, ry - 30), (shack[0] + 14, shack[1] + 1)], 1.3)
    if not globe: badlands(p, *U["south-dakota-badlands"])
    paper = p.onto(paper)
    # a few ranges and forests, Muse's own, clear of the landmarks
    clear = list(U.values()) + [ll(-71.6, 44.0), ll(-75.2, 39.95), shack]
    def free(x, y, d=26): return on_land(x, y) and all(math.hypot(x - a, y - b) > d for a, b in clear)
    for lo, la, w in ((-112, 47, 46), (-108, 38, 40), (-70, -22, 40), (-68, -38, 34), (10, 46.5, 30), (85, 31, 60), (100, 33, 40),
                      (40, 0, 34), (135, -24, 34), (20, 64, 28), (-96, 60, 30)):
        x, y = ll(lo, la)
        if free(x, y): put(paper, "hills", (x, y + 4), w)
    for lo, la in ((-100, 56), (-85, 52), (-120, 58), (25, 62), (60, 60), (95, 61), (120, 60), (-60, -8), (20, -4), (140, 64)):
        x, y = ll(lo, la)
        if free(x, y, 22):
            for k in range(3): MS.plant(paper, (X(x + k * 6 - 6), X(y + (k % 2) * 3)), X(r.uniform(8, 11)), r.randrange(999))
    if globe: return paper.convert("RGB"), {k: [round(v[0]), round(v[1])] for k, v in U.items()}
    # the landmarks
    B = LANDC   # each drawing on a solid backing: no coast or crack shows through it
    put(paper, "theatre", (U["the-strand-theatre"][0] + 9, U["the-strand-theatre"][1] + 3), 24, backing=B)   # just inland of the coast
    put(paper, "house", (U["hargrove-boarding-house"][0] - 6, U["hargrove-boarding-house"][1] + 2), 13, backing=B)
    put(paper, "water-tower", (U["santa-ana-depot"][0] - 4, U["santa-ana-depot"][1] + 2), 9, backing=B)
    put(paper, "barn-long", (U["santa-ana-depot"][0] + 6, U["santa-ana-depot"][1] + 3), 18, backing=B)
    put(paper, "castle", (U["the-castle-in-liechtenstein"][0], U["the-castle-in-liechtenstein"][1] + 3), 30, backing=B)
    put(paper, "palm-island", (U["barnabys-island"][0], U["barnabys-island"][1] + 8), 46)
    put(paper, "fort", (U["fort-alert"][0], U["fort-alert"][1] + 3), 22)   # on the ice's edge: nothing to hide, no halo
    put(paper, "shack", (shack[0], shack[1] + 2), 11, backing=(244, 248, 251))
    SEA = (222, 207, 179)   # the open sea's paper there (measured): Rudolf Island stands on the edge, hiding the edge line behind it
    put(paper, "hills", (rx, ry + 6), 22, backing=SEA); put(paper, "cabin", (rx + 3, ry + 2), 7)
    sx_, sy_ = next((x, y) for y in range(int(ry) + 10, int(ry) + 60) for x in range(int(rx) - 40, int(rx) + 20)   # well clear of ice and land
                    if all(not on_land(x + dx, y + dy) and not inside(ice, x + dx, y + dy) for dx in range(-20, 21, 4) for dy in (-14, -8, 0, 4)))
    put(paper, "dock-boat", (sx_, sy_ + 3), 26)
    print("Grave's ship at", sx_, sy_)
    world.ship = (sx_, sy_ + 3)
    return paper.convert("RGB"), {k: [round(v[0]), round(v[1])] for k, v in U.items()}


def sprites(out):
    """the landmark drawings alone, on clear backgrounds, for the globe to stand upright where they belong (a drawing
    printed into a globe's texture is squeezed sideways toward the poles: the fort at 82 N would be a sliver).
    Writes <out>/<name>.png and sprites.json: foot (lon, lat) and size in map units (1000 = once round the world)."""
    world()   # the flat map: its places, and where Grave's ship lies
    U = {k: ll(*v) for k, v in PLACES.items()}
    inv = lambda x, y: (round(x / WW * 360 - 180, 3), round(TOP - y / WH * (TOP - BOT), 3))
    B, SEA = LANDC, (222, 207, 179)
    jobs = {   # name: (foot in flat units, [stamp, dx, dy, w, backing] as the flat map lays them, or a pen drawing)
        "theatre": (U["the-strand-theatre"], [("theatre", 9, 3, 24, B)]),
        "house": (U["hargrove-boarding-house"], [("house", -6, 2, 13, B)]),
        "santa-ana": (U["santa-ana-depot"], [("water-tower", -4, 2, 9, B), ("barn-long", 6, 3, 18, B)]),
        "castle": (U["the-castle-in-liechtenstein"], [("castle", 0, 3, 30, B)]),
        "palm-island": (U["barnabys-island"], [("palm-island", 0, 8, 46, None)]),
        "fort": (world.fort, [("fort", 0, 3, 22, None)]),
        "shack": (ll(-74.0, 90.6), [("shack", 0, 2, 11, (244, 248, 251))]),
        "rudolf": (U["rudolf-island"], [("hills", 0, 6, 22, SEA), ("cabin", 3, 2, 7, None)]),
        "ship": (world.ship, [("dock-boat", 0, 0, 26, None)]),
        "westbrook": (U["westbrook"], "wall"),
        "badlands": (U["south-dakota-badlands"], "mesas"),
    }
    os.makedirs(out, exist_ok=True); meta = {}
    for name, (foot, what) in jobs.items():
        c = Image.new("RGBA", (WW * K, WH * K), (0, 0, 0, 0))
        if what in ("wall", "mesas"):
            p = Pen(WW * K, WH * K, seed=44)
            westbrook_wall(p, *foot) if what == "wall" else badlands(p, *foot)
            c = p.onto(c)
        else:
            for st, dx, dy, w, back in what: put(c, st, (foot[0] + dx, foot[1] + dy), w, backing=back)
        x0, y0, x1, y1 = c.getbbox()
        c.crop((x0, y0, x1, y1)).save(os.path.join(out, name + ".png"))
        lon, lat = inv((x0 + x1) / 2 / K, y1 / K)   # its bottom centre, where it stands
        if name == "westbrook": lon, lat = GLOBE_WB
        if name == "shack": lon, lat = GLOBE_SHACK
        meta[name] = {"lon": lon, "lat": lat, "w": round((x1 - x0) / K, 2), "h": round((y1 - y0) / K, 2)}
    json.dump(meta, open(os.path.join(out, "sprites.json"), "w"), indent=1)
    return meta


if __name__ == "__main__":
    if sys.argv[1:2] == ["globe"]:   # the atlas's globe: its texture, and the landmarks as sprites to stand on it
        base = os.path.join(APP, "..", "redesign-brief", "maps-composed")
        im, pins = world(globe=True); im.save(os.path.join(base, "map-world-globe.png"))
        print("globe", im.size, "checks passed")
        print(json.dumps(sprites(os.path.join(base, "globe-sprites"))))
        sys.exit()
    im, pins = world()
    out = os.path.join(APP, "..", "redesign-brief", "maps-composed", "map-world.png")
    os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out)
    json.dump(pins, open(out[:-4] + ".pins.json", "w"), indent=1)
    print(out, im.size, "checks passed;", len(pins), "pins")
