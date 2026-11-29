"""Redraw a painted map as an oblique (3/4 view, not to scale) ink-and-wash drawing: parchment, ink terrain drawn in
code (map_edits.Pen), and the landmarks cut from the place pictures (assets/wiki/places, already painted at a 3/4
angle), toned to sepia ink and laid on with a soft multiply so their paper disappears. Every landmark stands with its
foot on its atlas pin, so the live pins need no corrections.
usage: python research/map_compose.py city|north [out.png]      (writes redesign-brief/maps-composed/map-<id>.png)"""
import math, os, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from map_edits import Pen as _Pen, INK, SS


class Pen(_Pen):
    """map_edits' pen, with the heavier line of these larger drawings"""
    def line(self, pts, width=3.0, wob=1.0): super().line(pts, width * 1.6, wob * 1.6)

HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, "..")
PLACES = os.path.join(APP, "assets", "wiki", "places")
K = 3                                  # map units -> pixels (the atlas maps are 1000 units wide, the paintings 3000 px)
PAPER = (233, 220, 196)
STYLE = os.environ.get("MAPSTYLE", "paint")   # how landmarks are laid on: "paint" (toned watercolour) or "ink" (lines only)


def parchment(w, h, seed=7, tile=False):
    """aged paper: warm base, soft blotches, fibres and a darker rim; tile=True: no rim, and the blotches wrap round
    every edge, so copies of the paper laid side by side or stacked show no seam (the atlas's wrapping world)"""
    r = random.Random(seed)
    base = Image.new("RGB", (w, h), PAPER)
    bw, bh = w // 8, h // 8
    blot = Image.new("L", (bw * 3, bh * 3) if tile else (bw, bh), 128)
    d = ImageDraw.Draw(blot)
    for _ in range(900):
        x, y, s = r.uniform(0, w / 8), r.uniform(0, h / 8), r.uniform(4, 40)
        f = int(r.uniform(108, 150))
        for ox, oy in ([(i * bw, j * bh) for i in range(3) for j in range(3)] if tile else [(0, 0)]):
            d.ellipse((x + ox - s, y + oy - s, x + ox + s, y + oy + s), fill=f)
    blot = blot.filter(ImageFilter.GaussianBlur(18))
    if tile: blot = blot.crop((bw, bh, bw * 2, bh * 2))
    blot = blot.resize((w, h), Image.BICUBIC)
    dark = Image.new("RGB", (w, h), (196, 176, 140))
    out = Image.composite(dark, base, blot.point(lambda v: max(0, v - 118) * 3))
    rim = Image.new("L", (w, h), 0)
    if not tile:
        ImageDraw.Draw(rim).rectangle((0, 0, w, h), outline=255, width=int(min(w, h) * .06))
        rim = rim.filter(ImageFilter.GaussianBlur(min(w, h) * .05)).point(lambda v: int(v * .55))
        out = Image.composite(Image.new("RGB", (w, h), (170, 140, 100)), out, rim)
    specks = ImageDraw.Draw(out)
    for _ in range(int(w * h / 9000)):
        x, y = r.uniform(0, w), r.uniform(0, h); c = int(r.uniform(150, 190))
        specks.point((x, y), fill=(c, c - 20, c - 45))
    return out


class Wash:
    """watercolour tints under the ink: soft-edged shapes, multiplied onto the paper"""
    def __init__(self, w, h): self.im = Image.new("RGB", (w, h), (255, 255, 255)); self.d = ImageDraw.Draw(self.im)
    def poly(self, pts, rgb): self.d.polygon([(x * K, y * K) for x, y in pts], fill=rgb)
    def ellipse(self, cx, cy, rx, ry, rgb): self.d.ellipse(((cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K), fill=rgb)
    def onto(self, paper, blur=14):
        return ImageChops.multiply(paper, self.im.filter(ImageFilter.GaussianBlur(blur)))


def landmark(paper, pid, box, foot, width, fade=.2):
    """cut box (x0,y0,x1,y1 in the 1200x800 picture) from a place picture, tone it to sepia ink with a hint of its
    colour, and multiply it onto the map so the picture's own paper vanishes; its bottom centre lands on foot (units)"""
    src = Image.open(os.path.join(PLACES, pid + ".webp")).convert("RGB").crop(box)
    w = int(width * K); h = int(w * src.height / src.width)
    src = src.resize((w, h), Image.LANCZOS)
    if STYLE == "ink":   # pen and ink: what is darker than its surroundings, with the paper grain smoothed away
        g = src.convert("L").filter(ImageFilter.MedianFilter(5))
        lines = ImageChops.subtract(g.filter(ImageFilter.GaussianBlur(max(6, w // 60))), g).point(lambda v: 255 - min(255, max(0, int((v - 10) * 6))))
        ink = ImageChops.darker(lines.filter(ImageFilter.MinFilter(3)), g.point(lambda v: 255 if v > 95 else int(120 + v * 1.4)))
        tone = Image.merge("RGB", [ink.point(lambda v, c=c: int(c[0] + (c[1] - c[0]) * v / 255)) for c in ((46, 255), (25, 252), (16, 246))])
    else:                # the painting itself, toned toward the map's sepia, its pale paper lifted to white (invisible when multiplied)
        g = src.convert("L")
        sep = Image.merge("RGB", [g.point(lambda v, c=c: int(c[0] + (c[1] - c[0]) * v / 255)) for c in ((40, 255), (24, 250), (14, 238))])
        tone = Image.blend(sep, src, .55)
        tone = Image.eval(tone, lambda v: 255 if v > 226 else min(255, int(v * 1.08)))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse((w * fade * .5, h * fade * .4, w * (1 - fade * .5), h * (1 - fade * .25)), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(w * fade * .35))
    x, y = int(foot[0] * K - w / 2), int(foot[1] * K - h)
    region = paper.crop((x, y, x + w, y + h))
    paper.paste(Image.composite(ImageChops.multiply(region, tone), region, mask), (x, y))


# ---------- pen strokes for the oblique ink style ----------
def house(p, x, y, w=26, h=18, d=10, roof=12):
    """a small house in 3/4 view: front, side going back to the right, pitched roof (units; base front-left at x, y)"""
    X = lambda v: v * K
    fr = [(x, y), (x + w, y), (x + w, y - h), (x, y - h)]
    sd = [(x + w, y), (x + w + d, y - d * .6), (x + w + d, y - h - d * .6), (x + w, y - h)]
    rf = [(x - 2, y - h), (x + w / 2, y - h - roof), (x + w / 2 + d, y - h - roof - d * .6), (x + w + d + 2, y - h - d * .6), (x + w + 2, y - h)]
    for poly in (sd, fr, rf): p.d.polygon([(X(a) * SS, X(b) * SS) for a, b in poly], fill=PAPER + (255,))
    for poly in (fr, sd): p.line([(X(a), X(b)) for a, b in poly + [poly[0]]], 2.2)
    p.line([(X(x - 2), X(y - h)), (X(x + w / 2), X(y - h - roof)), (X(x + w + 2), X(y - h))], 2.2)
    p.line([(X(x + w / 2), X(y - h - roof)), (X(x + w / 2 + d), X(y - h - roof - d * .6)), (X(x + w + d + 2), X(y - h - d * .6))], 2.2)
    for k in range(4):   # roof hatching on the shaded side
        t = (k + 1) / 5
        p.line([(X(x + w / 2 + d * t), X(y - h - roof - d * .6 * t)), (X(x + w + 2 + d * t * .9), X(y - h - d * .6 * t + 1))], 1.1, .3)
    for k in range(3):   # side shading
        xx = x + w + d * (k + 1) / 4
        p.line([(X(xx), X(y - d * .6 * (k + 1) / 4 - 2)), (X(xx), X(y - h - d * .6 * (k + 1) / 4 + 2))], 1.0, .2)
    p.line([(X(x + w * .4), X(y)), (X(x + w * .4), X(y - h * .55)), (X(x + w * .6), X(y - h * .55)), (X(x + w * .6), X(y))], 1.6)   # door
    for wx in (x + w * .15, x + w * .72): p.line([(X(wx), X(y - h * .55)), (X(wx + w * .13), X(y - h * .55)), (X(wx + w * .13), X(y - h * .8)), (X(wx), X(y - h * .8)), (X(wx), X(y - h * .55))], 1.3)


def block(p, x, y, w=60, h=46, d=16, floors=4):
    """a tall city building in 3/4 view with rows of windows (the hospital, the alley's block)"""
    X = lambda v: v * K
    fr = [(x, y), (x + w, y), (x + w, y - h), (x, y - h)]
    sd = [(x + w, y), (x + w + d, y - d * .6), (x + w + d, y - h - d * .6), (x + w, y - h)]
    tp = [(x, y - h), (x + w, y - h), (x + w + d, y - h - d * .6), (x + d, y - h - d * .6)]
    for poly in (sd, fr, tp): p.d.polygon([(X(a) * SS, X(b) * SS) for a, b in poly], fill=PAPER + (255,))
    for poly in (fr, sd, tp): p.line([(X(a), X(b)) for a, b in poly + [poly[0]]], 2.4)
    for f in range(floors):
        yy = y - h * (f + .55) / floors
        for c in range(5):
            wx = x + w * (.08 + c * .18)
            p.line([(X(wx), X(yy)), (X(wx + w * .08), X(yy)), (X(wx + w * .08), X(yy - h * .1)), (X(wx), X(yy - h * .1)), (X(wx), X(yy))], 1.2, .2)
    for k in range(6): xx = x + w + d * (k + 1) / 7; p.line([(X(xx), X(y - d * .6 * (k + 1) / 7 - 2)), (X(xx), X(y - h - d * .6 * (k + 1) / 7 + 2))], 1.0, .2)


def mountain(p, x, y, w=70, h=55):
    """an inked peak: two slopes, a few hatch strokes down the shaded flank"""
    X = lambda v: v * K
    pk = (x + w * .5 + p.r.uniform(-4, 4), y - h)
    p.d.polygon([(X(x) * SS, X(y) * SS), (X(pk[0]) * SS, X(pk[1]) * SS), (X(x + w) * SS, X(y) * SS)], fill=PAPER + (255,))
    p.line([(X(x), X(y)), (X(pk[0] - w * .1), X(pk[1] + h * .25)), (X(pk[0]), X(pk[1])), (X(pk[0] + w * .15), X(pk[1] + h * .3)), (X(x + w), X(y))], 2.4, 1.4)
    for k in range(5):
        t = .25 + k * .14
        a = (pk[0] + (x + w - pk[0]) * t, pk[1] + (y - pk[1]) * t)
        p.line([(X(a[0]), X(a[1])), (X(a[0] - w * .09), X(a[1] + h * .22))], 1.3, .4)
    p.line([(X(pk[0]), X(pk[1])), (X(pk[0] - w * .05), X(pk[1] + h * .35))], 1.4, .5)   # the ridge line


def waves(p, x0, y0, x1, y1, n, avoid=lambda x, y: False):
    """little wave marks scattered over open water"""
    X = lambda v: v * K
    for _ in range(n):
        x, y = p.r.uniform(x0, x1), p.r.uniform(y0, y1)
        if avoid(x, y): continue
        s = p.r.uniform(6, 10)
        p.line([(X(x), X(y)), (X(x + s * .5), X(y - s * .35)), (X(x + s), X(y)), (X(x + s * 1.5), X(y - s * .35)), (X(x + s * 2), X(y))], 1.5, .3)


def road(p, pts, w=7, dashed=True):
    """a road as two inked edges with a dashed centre line (units)"""
    X = lambda v: v * K
    for side in (-1, 1):
        q = []
        for i, (x, y) in enumerate(pts):
            a = pts[min(i + 1, len(pts) - 1)]; b = pts[max(i - 1, 0)]
            dx, dy = a[0] - b[0], a[1] - b[1]; L = math.hypot(dx, dy) or 1
            q.append((X(x - dy / L * w * side), X(y + dx / L * w * side)))
        p.line(q, 2.2)
    if dashed:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay); n = int(L / 14)
            for k in range(n):
                t0, t1 = k / n, (k + .5) / n
                p.line([(X(ax + (bx - ax) * t0), X(ay + (by - ay) * t0)), (X(ax + (bx - ax) * t1), X(ay + (by - ay) * t1))], 1.4, .2)


def tree(p, x, y, r=9): p.tree(x * K, y * K, r * K)
def pine(p, x, y, h=26): p.pine(x * K, y * K, h * K)


# ---------- the City ----------
CITY_MARKS = (   # id, crop in its picture, foot (its atlas pin), width in units
    ("claridge-house", (260, 40, 940, 720), (240, 312), 125),
    ("the-white-cliffs", (300, 60, 1040, 700), (700, 312), 110),
    ("the-pontiac-vindago-theatre", (230, 40, 950, 540), (500, 290), 140),
    ("the-william-pines", (230, 0, 960, 720), (500, 590), 105),
    ("183-hollowing", (300, 110, 880, 650), (330, 625), 90),
    ("bransons-office", (300, 60, 880, 650), (815, 215), 78),
    ("the-palisades", (300, 120, 940, 680), (760, 150), 82))


def boxes(marks):
    """each landmark's footprint (x0, y0, x1, y1 in units), from its crop's shape"""
    out = []
    for _, (a, b, c, d), (fx, fy), w in marks:
        h = w * (d - b) / (c - a); out.append((fx - w / 2, fy - h, fx + w / 2, fy))
    return out


def city():
    W, H = 1000, 700
    paper = parchment(W * K, H * K, 11)
    wash = Wash(W * K, H * K)
    river = [(870, 0), (850, 160), (880, 330), (860, 520), (890, 700), (1000, 700), (1000, 0)]
    wash.poly(river, (196, 214, 222))
    wash.ellipse(500, 452, 92, 56, (214, 226, 196))       # Gresham Park's green
    wash.ellipse(115, 118, 82, 44, (196, 214, 222))       # Lake Regent
    paper = wash.onto(paper)
    p = Pen(W * K, H * K, seed=4)
    X = lambda v: v * K
    # the river's west bank, the boardwalk's planks along it, waves on the water
    bank = [(870, 0), (850, 160), (880, 330), (860, 520), (890, 700)]
    p.line([(X(a), X(b)) for a, b in bank], 3.0, 2.0)
    for (ax, ay), (bx, by) in zip(bank, bank[1:]):
        for k in range(14): t = k / 14; x, y = ax + (bx - ax) * t, ay + (by - ay) * t; p.line([(X(x), X(y)), (X(x + 9), X(y + 5))], 1.1, .3)
    waves(p, 905, 20, 990, 690, 55)
    for k in range(16):   # the boardwalk: loose planks on the bank below Branson's office
        y = 226 + k * 6.5; x = 852 - (y - 226) * .06
        p.line([(X(x - 10), X(y)), (X(x + 6), X(y - 2))], 1.2, .4)
    # streets: Windsor Street across the city, one more to the south, two running north-south, all clear of the landmarks
    road(p, [(40, 352), (420, 344), (840, 334)])
    road(p, [(40, 655), (470, 648), (860, 640)])
    road(p, [(152, 215), (157, 400), (165, 700)])
    road(p, [(392, 380), (397, 520), (402, 700)])
    road(p, [(612, 380), (620, 520), (628, 700)])
    road(p, [(600, 40), (606, 335)])
    # Gresham Park: pines round the duck pond, the pond, ducks
    p.ellipse(X(500), X(452), X(90), X(54), 2.0, gaps=7)
    p.ellipse(X(520), X(470), X(36), X(14), 2.0); p.water(X(520), X(470), X(36), X(14), rows=3)
    for x, y in ((438, 440), (452, 478), (468, 424), (560, 436), (578, 462), (548, 418), (430, 462), (585, 487)): pine(p, x, y, 24)
    for k in range(3): dx = 506 + k * 12; p.d.ellipse((dx * K * SS, 473 * K * SS, (dx + 4) * K * SS, 475.5 * K * SS), fill=INK)   # ducks
    # Lake Regent, out in the woods to the north-west
    p.ellipse(X(115), X(118), X(78), X(38), 2.4, gaps=6); p.water(X(115), X(118), X(78), X(38), rows=4)
    for k in range(18):
        a = k / 18 * 2 * math.pi
        pine(p, 115 + math.cos(a) * 98, 132 + math.sin(a) * 56, p.r.uniform(22, 30))
    # the hospital and the alley's cellar block, drawn (their pictures are interiors)
    block(p, 56, 525, 64, 50, 18, 4)
    p.line([(X(84), X(475)), (X(84), X(457))], 1.8); p.line([(X(84), X(457)), (X(98), X(462)), (X(84), X(467))], 1.6)   # a flag
    block(p, 278, 458, 42, 32, 12, 3)
    for k in range(4): p.line([(X(284 + k * 4), X(458 + k * 3)), (X(302 + k * 4), X(458 + k * 3))], 1.4)   # steps down into the alley
    # houses and trees, only where nothing else is
    keep = boxes(CITY_MARKS) + [(30, 50, 200, 200), (405, 390, 595, 515), (50, 455, 140, 532), (272, 418, 335, 470), (835, 0, 1000, 700)]
    roads_y, roads_x = (352, 655), (157, 397, 620)
    def free(x0, y0, x1, y1):
        if any(x0 < b[2] + 8 and x1 > b[0] - 8 and y0 < b[3] + 6 and y1 > b[1] - 6 for b in keep): return False
        if any(y0 - 10 < ry < y1 + 10 for ry in roads_y) or any(x0 - 10 < rx < x1 + 10 for rx in roads_x): return False
        return 20 < x0 and x1 < 980 and 20 < y0 and y1 < 692
    for row_y in range(120, 700, 34):   # dense rows of houses, as a city should be
        x = 30 + (row_y % 3) * 8
        while x < 830:
            w = p.r.uniform(18, 25)
            if free(x - 2, row_y - 30, x + w + 11, row_y + 1) and p.r.random() < .9: house(p, x, row_y, w, p.r.uniform(13, 18), 8, 9); keep.append((x - 2, row_y - 30, x + w + 11, row_y + 1))
            x += p.r.uniform(30, 38)
    for _ in range(140):
        x, y = p.r.uniform(30, 830), p.r.uniform(40, 690)
        if free(x - 8, y - 20, x + 8, y + 6): tree(p, x, y, p.r.uniform(8, 11)); keep.append((x - 8, y - 20, x + 8, y + 6))
    paper = p.onto(paper.convert("RGBA")).convert("RGB")
    for pid, box, foot, width in CITY_MARKS: landmark(paper, pid, box, foot, width)
    return paper


# ---------- the Far North ----------
def north():
    W, H = 1000, 760
    paper = parchment(W * K, H * K, 23)
    wash = Wash(W * K, H * K)
    ice = [(300, 140), (420, 70), (620, 60), (780, 110), (830, 220), (760, 360), (620, 420), (470, 430), (340, 380), (290, 260)]
    land = [(260, 520), (380, 470), (470, 455), (560, 470), (650, 455), (760, 500), (820, 600), (800, 760), (230, 760), (210, 640)]
    wash.poly([(0, 0), (1000, 0), (1000, 760), (0, 760)], (214, 226, 230))     # the Arctic sea
    wash.poly(ice, (240, 244, 246)); wash.poly(land, (233, 226, 210))
    wash.ellipse(760, 268, 46, 26, (226, 220, 204))                             # Rudolf Island
    paper = wash.onto(paper, 22)
    p = Pen(W * K, H * K, seed=9)
    X = lambda v: v * K
    def outline(poly, wid=3.0, wob=2.4):
        pts = [(X(a), X(b)) for a, b in poly + [poly[0]]]
        p.line(pts, wid, wob)
    outline(ice, 2.0, 2.0)
    for _ in range(40):   # cracks across the ice sheet
        x, y = p.r.uniform(340, 780), p.r.uniform(100, 400)
        if not (300 < x < 800): continue
        pts = [(x, y)]
        for k in range(3): x += p.r.uniform(8, 20); y += p.r.uniform(-8, 8); pts.append((x, y))
        p.line([(X(a), X(b)) for a, b in pts], 1.1, .6)
    outline(land[:-3] + [land[-3]], 3.0, 2.6)
    for (ax, ay), (bx, by) in zip(land, land[1:]):   # shore hatching on the land's north coast
        if ay > 600 or by > 600: continue
        for k in range(10): t = k / 10; x, y = ax + (bx - ax) * t, ay + (by - ay) * t; p.line([(X(x), X(y)), (X(x - 4), X(y - 9))], 1.1, .3)
    for x, y, w, h in ((300, 640, 80, 60), (370, 680, 90, 70), (460, 640, 70, 55), (540, 690, 95, 75), (630, 640, 80, 60), (700, 700, 85, 66), (250, 720, 70, 52)):
        mountain(p, x, y, w, h)
    # the ice wall behind Westbrook
    for k in range(9):
        x = 680 + k * 14; p.line([(X(x), X(170 - k * 3)), (X(x + 6), X(120 - k * 4)), (X(x + 14), X(166 - k * 3))], 1.6, .6)
    def at_sea(x, y):
        inside = lambda poly: sum(((a[1] > y) != (b[1] > y)) and (x < (b[0] - a[0]) * (y - a[1]) / ((b[1] - a[1]) or 1e-9) + a[0]) for a, b in zip(poly, poly[1:] + poly[:1])) % 2
        return not inside(ice) and not inside(land) and math.hypot(x - 760, (y - 268) * 1.6) > 60
    waves(p, 20, 20, 980, 740, 260, lambda x, y: not at_sea(x, y))
    # the march: Fort Alert across the ice to Westbrook, dashed
    route = [(508, 450), (530, 380), (560, 320), (590, 260), (625, 205)]
    for (ax, ay), (bx, by) in zip(route, route[1:]):
        for k in range(4): t0, t1 = k / 4, (k + .55) / 4; p.line([(X(ax + (bx - ax) * t0), X(ay + (by - ay) * t0)), (X(ax + (bx - ax) * t1), X(ay + (by - ay) * t1))], 2.4, .3)
    paper = p.onto(paper.convert("RGBA")).convert("RGB")
    for pid, box, foot, width in (
            ("fort-alert", (120, 250, 720, 560), (508, 464), 150),
            ("westbrook", (200, 40, 1200, 640), (640, 190), 170),
            ("the-fishing-shack", (320, 150, 880, 730), (592, 236), 70),
            ("rudolf-island", (0, 280, 760, 760), (743, 270), 110)):
        landmark(paper, pid, box, foot, width)
    return paper


if __name__ == "__main__":
    which = sys.argv[1]
    im = {"city": city, "north": north}[which]()
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(APP, "..", "redesign-brief", "maps-composed", "map-%s.png" % which)
    os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out); print(out, im.size)
