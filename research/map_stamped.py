"""The City and the Far North rebuilt from Muse's own map drawings (map_stamps.py): parchment, ink roads, coasts and ice
drawn in code, every building, mountain and forest cut from Muse's other maps. Oblique, not to scale, but laid out by
what the stories say (the FACTS below), and each map refuses to save if a check fails.
usage: python research/map_stamped.py city|north   -> redesign-brief/maps-composed/map-<id>.png, and the pins it used"""
import json, math, os, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import map_stamps as MS
from map_compose import parchment, Wash, Pen, K, APP

X = lambda v: v * K
INKC = (46, 27, 18, 255)
PAPERC = (233, 220, 196, 255)


def inside(poly, x, y):
    return sum(((a[1] > y) != (b[1] > y)) and (x < (b[0] - a[0]) * (y - a[1]) / ((b[1] - a[1]) or 1e-9) + a[0])
               for a, b in zip(poly, poly[1:] + poly[:1])) % 2 == 1


def seg_dist(px, py, a, b):
    (ax, ay), (bx, by) = a, b
    L = (bx - ax) ** 2 + (by - ay) ** 2 or 1e-9
    t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L))
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay))


def box_hits_road(box, roads, pad):
    x0, y0, x1, y1 = box
    pts = [(x0 + (x1 - x0) * i / 6, y0 + (y1 - y0) * j / 4) for i in range(7) for j in range(5)]
    return any(min(seg_dist(x, y, a, b) for a, b in zip(r, r[1:])) < hw + pad for r, hw in roads for x, y in pts)


def dashes(p, pts, w=2.0):
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(2, int(math.hypot(bx - ax, by - ay) / 14))
        for k in range(n):
            t0, t1 = k / n, (k + .55) / n
            p.line([(X(ax + (bx - ax) * t0), X(ay + (by - ay) * t0)), (X(ax + (bx - ax) * t1), X(ay + (by - ay) * t1))], w, .3)


def draw_roads(p, roads):
    """streets as one network: every road's ink edge first, then all their paper insides, then the centre dashes, so
    crossings join cleanly instead of overlapping"""
    S = lambda pts: [(X(a) * 4, X(b) * 4) for a, b in pts]   # Pen draws at 4x supersampling
    for r, hw in roads: p.d.line(S(r), fill=INKC, width=int(X(2 * hw + 1.6) * 4), joint="curve")
    for r, hw in roads: p.d.line(S(r), fill=PAPERC, width=int(X(2 * hw - 1.6) * 4), joint="curve")
    for r, hw in roads:
        for (ax, ay), (bx, by) in zip(r, r[1:]):
            L = math.hypot(bx - ax, by - ay); n = int(L / 16)
            for k in range(n):
                t0, t1 = (k + .2) / n, (k + .6) / n
                mx, my = ax + (bx - ax) * (t0 + t1) / 2, ay + (by - ay) * (t0 + t1) / 2
                if any(min(seg_dist(mx, my, a, b) for a, b in zip(o, o[1:])) < ohw + 4 for o, ohw in roads if o is not r): continue   # no dashes through a crossing
                p.d.line(S([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)]), fill=INKC, width=int(X(.9) * 4))


def put(paper, name, foot, w, flip=False, backing=None):
    """a Muse drawing standing at foot (units), w units wide; returns its box in units"""
    sw, sh = MS.put(paper, name, (X(foot[0]), X(foot[1])), width=X(w), flip=flip, backing=backing)
    return (foot[0] - w / 2, foot[1] - sh / K, foot[0] + w / 2, foot[1])


def range_of_hills(paper, x0, x1, y, rows=3, seed=1, canvas_h=760):
    """a mountain range from Muse's small range (complete peaks), back rows smaller and higher, front rows larger"""
    r = random.Random(seed); boxes = []
    for row in range(rows):
        w = 150 + row * 40; yy = y + row * 34; x = x0 + r.uniform(0, 40)
        while x < x1:
            boxes.append(put(paper, "hills", (x, min(yy, canvas_h - 4)), w * r.uniform(.85, 1.1), flip=r.random() < .5))
            x += w * r.uniform(.55, .75)
    return boxes


# ---------------------------------------------------------------- the Far North
NORTH_FACTS = """Fort Alert: on land, the northern tip of Ellesmere Island (AMV 9).
The route: about 500 miles north-by-northwest from Fort Alert, all over the frozen Arctic Sea (AMV 9).
Westbrook: a 200-ft wall of ice ('an ice shear'), the station hidden inside; a white iron stairwell zigzags up to its door (AMV 9).
The fishing shack: on the frozen sea, a short way (80 yards to a quarter-mile) from the wall; the stairwell is ten minutes' drive on (AMV 9, 23).
Rudolf Island: Franz Josef Land, on the edge of the permanent ice shelf, where open sea meets hard ice; Grave lands by boat and crosses the ice (AMV 23)."""


def north():
    W, H = 1000, 760
    land = [(0, 760), (0, 560), (120, 545), (225, 520), (290, 470), (345, 478), (392, 530), (480, 580), (560, 640), (600, 760)]
    sea = [(650, 760), (700, 650), (800, 575), (900, 530), (1000, 505), (1000, 760)]
    wall_base = 190
    fort, shack, stairs, rudolf = (300, 486), (196, 216), (330, wall_base), (838, 566)
    route = [fort, (282, 420), (252, 340), (222, 270), (200, 228)]
    grave = [(818, 548), (700, 470), (560, 380), (420, 290), (300, 236), (214, 220)]
    # checks
    assert inside(land, *fort) and not inside(sea, *fort), "Fort Alert must stand on land"
    for x, y in route + grave[1:]: assert not inside(sea, x, y), "routes run over ice or land, never open water"
    assert all(not inside(land, x, y) for x, y in route[1:]), "the route leaves the land at the fort"
    dx, dy = route[-1][0] - fort[0], route[-1][1] - fort[1]
    assert -40 < math.degrees(math.atan2(dx, -dy)) < -10, "north-by-northwest from Fort Alert"
    assert 10 < shack[1] - wall_base < 45 and not inside(land, *shack) and not inside(sea, *shack), "the shack: on the ice just south of the wall"
    assert 60 < stairs[0] - shack[0] < 220, "the stairwell is a short drive along the wall from the shack"
    assert min(seg_dist(*rudolf, a, b) for a, b in zip(sea, sea[1:])) < 20, "Rudolf Island sits on the ice edge"
    paper = parchment(W * K, H * K, 23)
    wash = Wash(W * K, H * K)
    wash.poly([(0, 0), (1000, 0), (1000, 760), (0, 760)], (240, 244, 247))   # all ice...
    wash.poly(land, (236, 226, 206)); wash.poly(sea, (204, 218, 226))         # ...but the land and the open sea
    paper = wash.onto(paper, 16).convert("RGBA")
    # open water only past the ice edge: Muse's wave marks, masked to the sea
    wv = MS.stamp("waves"); tw, th = wv.size
    sea_l = Image.new("RGBA", paper.size, (0, 0, 0, 0))
    for ty in range(0, paper.height, th):
        for tx in range(0, paper.width, tw): sea_l.alpha_composite(wv, (tx, ty))
    m = Image.new("L", paper.size, 0); ImageDraw.Draw(m).polygon([(X(a), X(b)) for a, b in sea], fill=255)
    sea_l.putalpha(ImageChops.multiply(sea_l.split()[3], m.filter(ImageFilter.MinFilter(41))))
    paper.alpha_composite(sea_l)
    p = Pen(W * K, H * K, seed=9)
    p.line([(X(a), X(b)) for a, b in land[1:-1]], 2.4, 2.0)                    # Ellesmere's coast
    for (ax, ay), (bx, by) in zip(land[1:-1], land[2:-1]):                     # its shore hatching
        for k in range(8): t = k / 8; x, y = ax + (bx - ax) * t, ay + (by - ay) * t; p.line([(X(x), X(y)), (X(x - 3), X(y + 8))], 1.0, .3)
    edge = sea[:-1]                                                             # the ice edge: broken, blocky
    p.line([(X(a), X(b)) for a, b in edge], 2.2, 3.0)
    for (ax, ay), (bx, by) in zip(edge, edge[1:]):
        for k in range(10):
            t = k / 10; x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            p.line([(X(x), X(y)), (X(x + 6), X(y + 3)), (X(x + 4), X(y + 9))], 1.1, .4)
    for x, y in ((760, 650), (850, 600), (930, 580), (720, 720)): p.ellipse(X(x), X(y), X(10), X(4), 1.1, wob=.4)   # floes
    # the frozen sea: sharp cracks and low drifts (never wavy: that reads as water)
    for _ in range(80):
        x, y = p.r.uniform(10, 990), p.r.uniform(wall_base + 12, 740)
        if inside(land, x, y) or inside(sea, x, y): continue
        a = p.r.uniform(0, math.pi); pts = [(x, y)]
        for k in range(2): a += p.r.uniform(-.9, .9); L = p.r.uniform(10, 22); x += math.cos(a) * L; y += math.sin(a) * L * .5; pts.append((x, y))
        if all(not inside(land, u, v) and not inside(sea, u, v) and v > wall_base + 8 for u, v in pts): p.line([(X(u), X(v)) for u, v in pts], 1.0, .1)
    for _ in range(90):
        x, y = p.r.uniform(10, 980), p.r.uniform(wall_base + 14, 740)
        if all(not inside(land, u, y) and not inside(sea, u, y) for u in (x, x + 16)): p.line([(X(x), X(y)), (X(x + 7), X(y - 1.5)), (X(x + 16), X(y))], .9, .2)
    # Westbrook's wall of ice, the full width of the map
    r2 = random.Random(31); top = []; x = -10
    while x < W + 10:
        top.append((x, 120 - r2.uniform(0, 28) - 14 * math.sin(x / 300))); x += r2.uniform(9, 22)
    back = [(a + 16, b - 14) for a, b in top]
    P = lambda pts: [(X(a) * 4, X(b) * 4) for a, b in pts]
    p.d.polygon(P(top + back[::-1]), fill=(246, 249, 250, 255))
    p.d.polygon(P(top + [(W + 10, wall_base), (-10, wall_base)]), fill=(232, 238, 242, 255))
    p.line([(X(a), X(b)) for a, b in back], 1.4, .8); p.line([(X(a), X(b)) for a, b in top], 2.2, .6)
    p.line([(X(-10), X(wall_base)), (X(W + 10), X(wall_base))], 2.0, 1.0)
    def crest(x): return next((ay + (by - ay) * (x - ax) / ((bx - ax) or 1) for (ax, ay), (bx, by) in zip(top, top[1:]) if ax <= x <= bx), 120)
    for _ in range(420):
        x = r2.uniform(0, W)
        if abs(x - stairs[0] - 2) < 20: continue
        y0 = crest(x) + r2.uniform(3, 10); L = r2.uniform(6, 20) if r2.random() < .85 else r2.uniform(30, 60)
        p.line([(X(x), X(y0)), (X(x + r2.uniform(-1.5, 1.5)), X(min(wall_base - 2, y0 + L)))], .8, .3)
    for _ in range(140):
        x = r2.uniform(0, W)
        if abs(x - stairs[0] - 2) < 20: continue
        p.line([(X(x), X(wall_base - 1)), (X(x + r2.uniform(-1, 1)), X(wall_base - r2.uniform(4, 12)))], .8, .2)
    sx = stairs[0]; door_y = crest(sx) + 16
    stair = [(sx, wall_base + 1), (sx + 14, wall_base - 16)]
    while stair[-1][1] - 18 > door_y: stair.append((sx + (-10 if len(stair) % 2 == 0 else 12), stair[-1][1] - 18))
    stair.append((sx + 2, door_y + 9))
    for dx in (0, 4): p.line([(X(a + dx), X(b)) for a, b in stair], 1.6, .2)
    for (ax, ay), (bx, by) in zip(stair, stair[1:]):
        for k in range(1, 5): t = k / 5; xx, yy = ax + (bx - ax) * t, ay + (by - ay) * t; p.line([(X(xx), X(yy)), (X(xx + 4), X(yy))], 1.0, .1)
    p.d.rectangle((X(sx - 2) * 4, X(door_y) * 4, X(sx + 6) * 4, X(door_y + 9) * 4), fill=(70, 50, 38, 255))
    dashes(p, route + [(stairs[0] - 30, wall_base + 8), (stairs[0], wall_base + 4)], 2.0)   # the jeep-ski north, then along the wall
    dashes(p, grave, 1.4)                                                                   # Grave's crossing from Rudolf Island
    paper = p.onto(paper)
    boxes = range_of_hills(paper, 0, 560, 640, rows=3, seed=4, canvas_h=H)   # Ellesmere's mountains, peaks whole
    for b in boxes: assert b[1] >= 0, "mountain peaks inside the map"
    put(paper, "pines", (140, 600), 80)
    put(paper, "hills", (rudolf[0], rudolf[1] + 6), 80)        # Rudolf Island's crags
    put(paper, "cabin", (rudolf[0] + 4, rudolf[1] - 4), 20)    # its row of frosted buildings
    put(paper, "dock-boat", (920, 700), 120)                    # Grave's ship, in the open sea
    put(paper, "shack", shack, 48)
    put(paper, "fort", fort, 96)
    pins = {"fort-alert": list(fort), "westbrook": [stairs[0] + 2, int(door_y + 10)], "the-fishing-shack": list(shack), "rudolf-island": list(rudolf)}
    return paper.convert("RGB"), pins


# ---------------------------------------------------------------- the City
CITY_FACTS = """Claridge House: 70 Windsor Street, balcony over the treetops of the Windsor Parks (AMV 14, 15).
The White Cliffs: Sherwin's building, on Windsor Street (AMV 6).
The Pontiac Vindago Theatre: directly across the street from Gresham Park (AMV 16).
Gresham Park: runs westerly several blocks; leave it, cross Fourth Street, turn right down Hollowing Avenue (AMV 16).
183 Hollowing: down Hollowing Avenue, which grows residential and poor toward the south (AMV 16).
The William Pines: a half block or so beyond Gresham Park, along Fourth Street (AMV 16, 18, 20).
Branson's office: down a long alley and across the boardwalk, near the water (AMV 12).
The Alley: a thin cobbled way; Barrel-Bain drinks there after the restaurant on 7th Street (AMV 13, 15).
Lake Regent: outside the city, a single-lane road out through the Bristol forest; Bowman runs Windsor, Fourth, through the park, to the edge (AMV 20)."""


def city():
    W, H = 1000, 700
    hw = 8
    windsor = ([(150, 170), (905, 170)], hw)
    park_st = ([(150, 330), (905, 330)], hw)
    south_st = ([(150, 560), (905, 560)], hw)
    fourth = ([(720, 60), (720, 700)], hw)
    seventh = ([(230, 170), (230, 700)], hw)
    hollowing = ([(820, 330), (820, 700)], hw)
    riverside = ([(905, 0), (905, 700)], hw)
    west_edge = ([(150, 170), (150, 560)], hw)
    lake_drive = ([(150, 330), (118, 360), (98, 410), (92, 446)], 5)
    roads = [windsor, park_st, south_st, fourth, seventh, hollowing, riverside, west_edge, lake_drive]
    # every road ends on another road or the edge of the map (Lake Drive ends at the lake; Fourth runs on north out of town)
    for r, _ in roads:
        for end in (r[0], r[-1]):
            on_edge = end[0] <= 0 or end[0] >= W or end[1] <= 0 or end[1] >= H or end[1] <= 60
            joined = any(min(seg_dist(*end, a, b) for a, b in zip(o, o[1:])) < 1 for o, _ in roads if o is not r)
            assert on_edge or joined or r is lake_drive[0], ("road end not joined", end)
    park = (380, 346, 706, 474)   # x0, y0, x1, y1
    L = {   # place: (stamp, foot, width)
        "claridge-house": ("tower", (430, 160), 56),
        "the-white-cliffs": ("tower", (620, 160), 46),
        "the-pontiac-vindago-theatre": ("theatre", (543, 320), 116),
        "the-william-pines": ("big-house", (650, 548), 84),
        "183-hollowing": ("house", (790, 660), 40),
        "bransons-office": ("capitol", (858, 260), 64),
        "the-alley": ("cabin", (262, 452), 34),
        "st-james-hospital": ("manor", (330, 660), 70),
    }
    th, tf, tw = L["the-pontiac-vindago-theatre"]
    assert park[0] < tf[0] < park[2] and 0 < park[1] - tf[1] < 40, "the theatre faces the park across the street"
    assert park[2] < fourth[0][0][0] and fourth[0][0][0] - park[2] < 30, "Fourth Street runs along the park's east end"
    assert park[2] - park[0] > 250, "the park runs westerly several blocks"
    pf = L["the-william-pines"][1]
    assert abs(pf[0] - fourth[0][0][0]) < 90 and 0 < pf[1] - park[3] < 110, "the William Pines: half a block beyond the park, on Fourth"
    hf = L["183-hollowing"][1]
    assert abs(hf[0] - hollowing[0][0][0]) < 50 and hf[1] > south_st[0][0][1], "183 Hollowing: down Hollowing Avenue, to the south"
    for k in ("claridge-house", "the-white-cliffs"): assert abs(L[k][1][1] - windsor[0][0][1]) < 15, k + " is on Windsor Street"
    paper = parchment(W * K, H * K, 11)
    wash = Wash(W * K, H * K)
    river = [(925, 0), (935, 200), (922, 420), (938, 700), (1000, 700), (1000, 0)]
    wash.poly(river, (196, 214, 222))
    wash.poly([(park[0], park[1]), (park[2], park[1]), (park[2], park[3]), (park[0], park[3])], (214, 226, 196))
    wash.ellipse(70, 500, 62, 34, (196, 214, 222))
    paper = wash.onto(paper, 10).convert("RGBA")
    p = Pen(W * K, H * K, seed=4)
    p.line([(X(a), X(b)) for a, b in river[:4]], 2.4, 1.6)
    for k in range(70): y = k * 10; x = 913; p.line([(X(x), X(y)), (X(x + 7), X(y + 3))], 1.0, .2)   # the boardwalk's planks along the water
    draw_roads(p, roads)
    p.line([(X(park[0]), X(park[1])), (X(park[2]), X(park[1])), (X(park[2]), X(park[3])), (X(park[0]), X(park[3])), (X(park[0]), X(park[1]))], 1.4, .6)
    p.ellipse(X(470), X(430), X(40), X(16), 1.8); p.water(X(470), X(430), X(40), X(16), rows=3)   # the duck pond
    p.ellipse(X(70), X(500), X(60), X(32), 2.2, gaps=6); p.water(X(70), X(500), X(60), X(32), rows=4)   # Lake Regent
    dashes(p, [(275, 452), (300, 470), (330, 474)], 1.2)   # the thin cobbled way to the Alley
    paper = p.onto(paper)
    for y in range(30, 700, 120): MS.put(paper, "waves", (X(962), X(y + 90)), width=X(60))
    keep = [(0, 380, 150, 700), park, (910, 0, 1000, 700)]
    keep.append(put(paper, "pines", (60, 440), 110)); keep.append(put(paper, "pines-2", (110, 640), 100))   # the Bristol forest round the lake
    for x, y in ((400, 300), (455, 300), (402, 250)): keep.append(put(paper, "tall-pines", (x, y), 34))   # the Windsor Parks' treetops
    for x, y in ((420, 470), (600, 400), (660, 460), (560, 470), (395, 400)): put(paper, "tall-pines", (x, y), 28)
    for name, (stamp, foot, w) in L.items():
        b = put(paper, stamp, foot, w)
        assert not box_hits_road((b[0] + 3, b[1] + 3, b[2] - 3, b[3] - 1), roads, 0), name + " stands clear of the roads"
        keep.append((b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4))
    r = random.Random(5); kinds = ["house", "house-2", "cottage", "cabin"]
    for row_y in range(108, 700, 40):
        x = 160 + (row_y % 3) * 7
        while x < 890:
            w = r.uniform(24, 31); bx = (x, row_y - w * .95, x + w, row_y)
            if not any(bx[0] < k[2] and bx[2] > k[0] and bx[1] < k[3] and bx[3] > k[1] for k in keep) and not box_hits_road(bx, roads, 3) and bx[1] > 62 and r.random() < .9:
                put(paper, r.choice(kinds), (x + w / 2, row_y), w); keep.append((bx[0] - 3, bx[1] - 2, bx[2] + 3, bx[3] + 2))
            x += r.uniform(32, 40)
    pins = {k: [round(v[1][0]), round(v[1][1])] for k, v in L.items()}
    pins.update({"gresham-park": [540, 420], "windsor-street": [300, 170], "lake-regent": [70, 500]})
    return paper.convert("RGB"), pins


# ---------------------------------------------------------------- Washington Street (Sherwin's boyhood)
BOYHOOD_FACTS = """Washington Street: Sherwin's boyhood street; No. 57 is the little blue house with a great wooden bird feeder (AMV 44).
The forbidden woods: beyond the creek behind the little blue house; a silent creek slinks away in the backyard; the woods go on forever (AMV 44, 45).
The Antioch house: the huge gothic home on a street close to Sherwin's, spoken of as Elm Street; it has a pool below its second-floor window (AMV 5).
The secret tree: a pond in the woods behind Sherwin's elementary school, with a great birch at its centre (AMV 17)."""


def boyhood():
    W, H = 1000, 700
    street = ([(0, 470), (1000, 470)], 8)
    elm = ([(620, 470), (620, 700)], 7)
    roads = [street, elm]
    creek_y = 352
    no57, antioch, school = (480, 452), (704, 608), (190, 586)
    pool = (672, 628, 740, 656)   # x0, y0, x1, y1
    pond = (196, 662)
    assert abs(no57[1] - (street[0][0][1] - street[1])) < 12, "No. 57 stands on Washington Street"
    assert creek_y < no57[1] - 60, "the creek runs behind the houses"
    assert abs(antioch[0] - elm[0][0][0]) < 110 and antioch[1] > street[0][0][1] + 60, "the Antioch house is on Elm Street, off Washington"
    assert math.hypot(antioch[0] - no57[0], antioch[1] - no57[1]) < 300, "the Antioch house is close to Sherwin's street (AMV 5)"
    assert pool[0] < antioch[0] < pool[2] + 30 and pool[1] > antioch[1] - 30, "its pool beside the house, below its windows"
    assert pond[1] > school[1] and abs(pond[0] - school[0]) < 60, "the pond is in the woods behind the school"
    paper = parchment(W * K, H * K, 31)
    wash = Wash(W * K, H * K)
    wash.ellipse((pool[0] + pool[2]) / 2, (pool[1] + pool[3]) / 2, (pool[2] - pool[0]) / 2, (pool[3] - pool[1]) / 2, (176, 206, 224))
    paper = wash.onto(paper, 4).convert("RGBA")
    p = Pen(W * K, H * K, seed=12)
    draw_roads(p, roads)
    pc, pr = ((pool[0] + pool[2]) / 2, (pool[1] + pool[3]) / 2), ((pool[2] - pool[0]) / 2, (pool[3] - pool[1]) / 2)
    p.ellipse(X(pc[0]), X(pc[1]), X(pr[0]), X(pr[1]), 1.8, wob=.3); p.water(X(pc[0]), X(pc[1]), X(pr[0]), X(pr[1]), rows=2)
    paper = p.onto(paper)
    # the woods beyond the creek, on and on to the top of the map
    # the woods: Muse's own pines planted one by one in staggered rows, back to front (each hides the ones behind),
    # smaller and closer together toward the back, so they go on and on
    rr = random.Random(21); y = 30; row = 0
    while y < creek_y - 4:
        h = 20 + (y / creek_y) ** 1.3 * 46                       # tree height in units, by depth
        x = -10 + (row % 2) * h * .32 + rr.uniform(0, h * .2)
        while x < W + 10:
            MS.plant(paper, (X(x + rr.uniform(-h * .08, h * .08)), X(y + rr.uniform(-2, 2))), X(h * rr.uniform(.88, 1.12)), rr.randrange(999))
            x += h * rr.uniform(.85, 1.25)
        y += h * .52; row += 1
    # the creek, behind the houses, the full width
    put(paper, "creek", (W / 2, creek_y + 22), W)
    # Washington Street's row of houses, No. 57 the blue one
    r = random.Random(8); x = 40
    while x < W - 20:
        if abs(x - no57[0]) > 60: put(paper, r.choice(["house", "house-2"]), (x, no57[1]), 52)
        x += r.uniform(78, 92)
    put(paper, "blue-house", no57, 74)
    # south of the street: the school, its woods and the pond behind; Elm Street and the Antioch house
    put(paper, "manor", school, 104)
    rs = random.Random(3)   # the woods behind the school, round its pond
    for y in (640, 664, 688, 712):
        for x in range(10, 400, 40):
            if abs(x - pond[0]) < 70 and y < 700: continue   # the pond's clearing
            MS.plant(paper, (X(x + rs.uniform(-6, 6)), X(y + rs.uniform(-3, 3))), X(rs.uniform(34, 42)), rs.randrange(999))
    put(paper, "pond-birch", pond, 90)
    put(paper, "gothic", antioch, 62)
    for x in (430, 530): put(paper, r.choice(["house", "house-2"]), (x, 560), 46)   # the far side of Washington Street
    for x in (430, 530): put(paper, r.choice(["house", "house-2"]), (x, 660), 46)
    for x, y in ((800, 560), (890, 560), (970, 560), (820, 670), (920, 670)): put(paper, r.choice(["house", "house-2"]), (x, y), 44)

    for nm, (st, ft, w) in {"school": ("manor", school, 104), "antioch": ("gothic", antioch, 62), "no57": ("blue-house", no57, 74)}.items():
        h = MS.stamp(st).height * (w * K / MS.stamp(st).width) / K
        assert not box_hits_road((ft[0] - w / 2 + 3, ft[1] - h + 3, ft[0] + w / 2 - 3, ft[1] - 2), roads, 0), nm + " stands clear of the roads"
    pins = {"washington-street": [no57[0], no57[1]], "the-forbidden-woods": [500, 220], "the-antioch-house": list(antioch),
            "the-secret-tree-in-the-pond": [pond[0], pond[1] - 10]}
    return paper.convert("RGB"), pins


if __name__ == "__main__":
    which = sys.argv[1]
    im, pins = {"city": city, "north": north, "boyhood": boyhood}[which]()
    out = os.path.join(APP, "..", "redesign-brief", "maps-composed", "map-%s.png" % which)
    os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out)
    json.dump(pins, open(out[:-4] + ".pins.json", "w"), indent=1)
    print(out, im.size, "checks passed;", len(pins), "pins")
