"""Hand edits to the painted maps, in their own ink style: places the paintings left out, drawn where the stories put them.
Lines are dark sepia (#2e1910, sampled from the maps), slightly wobbly, drawn 4x and scaled down so they are soft like
the rest. usage: python research/map_edits.py <maps folder in> <maps folder out>     self-check: --test"""
import math, os, random, sys
from PIL import Image, ImageDraw

INK = (46, 25, 16, 255)
SS = 4   # supersampling


class Pen:
    def __init__(self, w, h, seed):
        self.layer = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.layer); self.r = random.Random(seed)

    def j(self, v, amt=1.2):   # hand wobble, in map-px
        return v + self.r.uniform(-amt, amt)

    def line(self, pts, width=3.0, wob=1.0):
        out = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 6))
            for k in range(n):
                t = k / n
                out.append(((x0 + (x1 - x0) * t + self.r.uniform(-wob, wob) * .5) * SS, (y0 + (y1 - y0) * t + self.r.uniform(-wob, wob) * .5) * SS))
        out.append((pts[-1][0] * SS, pts[-1][1] * SS))
        self.d.line(out, fill=INK, width=max(1, int(width * SS)), joint="curve")

    def ellipse(self, cx, cy, rx, ry, width=3.0, gaps=0, wob=1.0):
        pts = []
        for k in range(0, 49):
            a = k / 48 * 2 * math.pi
            k2 = 1 + wob * (.06 * math.sin(3 * a + 1.3) + .04 * math.sin(5 * a))   # organic, not a perfect oval (wob 0: a clean ring)
            pts.append((cx + math.cos(a) * rx * k2, cy + math.sin(a) * ry * k2))
        if gaps:   # broken outline, as the painter's lakes
            for g in range(0, 48, 48 // gaps): self.line(pts[g:g + 48 // gaps - 3], width)
        else: self.line(pts, width)
        return pts

    def water(self, cx, cy, rx, ry, rows=5):   # short horizontal hatch strokes inside a pond
        for i in range(rows):
            y = cy - ry * .55 + i * ry * 1.1 / max(1, rows - 1)
            half = rx * math.sqrt(max(0, 1 - ((y - cy) / ry) ** 2)) * .7
            x = cx - half + self.r.uniform(0, half * .4)
            while x < cx + half - 8:
                L = self.r.uniform(10, 22); self.line([(x, y), (x + L, y + self.r.uniform(-1.5, 1.5))], 1.6, .6); x += L + self.r.uniform(8, 16)

    def reeds(self, x, y, n=5, h=26):
        for i in range(n):
            bx = x + i * 5 + self.r.uniform(-1.5, 1.5); hh = h * self.r.uniform(.7, 1.1)
            self.line([(bx, y), (bx + self.r.uniform(-3, 3), y - hh)], 1.3, .4)
            if i % 2 == 0:   # a cattail head
                tx = bx + self.r.uniform(-1, 1); self.d.ellipse(((tx - 1.7) * SS, (y - hh - 1) * SS, (tx + 1.7) * SS, (y - hh + 5) * SS), fill=INK)

    def tuft(self, x, y):   # marsh grass
        for a in (-30, -12, 0, 14, 32):
            L = self.r.uniform(8, 13); r = math.radians(a - 90)
            self.line([(x, y), (x + math.cos(r) * L, y + math.sin(r) * L)], 1.5, .3)

    def cabin(self, x, y, w=34, h=22):   # a small gabled cabin, base centre at (x, y), with a door and a window
        L, R, T = x - w / 2, x + w / 2, y - h
        self.d.polygon([(L * SS, y * SS), (R * SS, y * SS), (R * SS, T * SS), (x * SS, (T - h * .55) * SS), (L * SS, T * SS)], fill=(233, 220, 196, 255))
        self.line([(L, y), (L, T), (x, T - h * .55), (R, T), (R, y), (L, y)], 2.6)
        self.line([(L - 3, T + 1), (x, T - h * .55 - 2), (R + 3, T + 1)], 2.6)
        for k in range(1, 4): self.line([(x - w * .12 * k, T - h * .55 + 5 * k + 1), (x - w * .12 * k - 4, T - h * .55 + 5 * k + 4)], 1.2, .2)   # roof hatching
        self.line([(x - 4, y), (x - 4, y - 11), (x + 3, y - 11), (x + 3, y)], 1.8)
        self.line([(L + 5, T + 6), (L + 11, T + 6), (L + 11, T + 12), (L + 5, T + 12), (L + 5, T + 6)], 1.6)

    def corn(self, x, y, h=30):   # a corn stalk: stem, alternating leaves, a tassel
        self.line([(x, y), (x + self.r.uniform(-2, 2), y - h)], 1.8, .3)
        for k in range(3):
            yy = y - h * (.3 + .22 * k); s = 1 if k % 2 else -1
            self.line([(x, yy), (x + s * 7, yy - 5), (x + s * 11, yy - 2)], 1.4, .2)
        self.line([(x - 3, y - h - 3), (x, y - h), (x + 3, y - h - 3)], 1.3, .2)

    def tree(self, x, y, r=11):   # a round-crowned tree as the painter draws them: scribbled crown, short trunk
        self.d.ellipse(((x - r) * SS, (y - 2 * r) * SS, (x + r) * SS, y * SS), fill=(233, 220, 196, 255))
        self.ellipse(x, y - r, r, r, 2.2)
        for k in range(3): self.line([(x - r * .5 + k * r * .4, y - r * 1.4), (x - r * .3 + k * r * .4, y - r * .9)], 1.2, .4)
        self.line([(x, y), (x, y + r * .9)], 2.4, .2)

    def birch(self, x, y, h=34):   # a thin pale trunk with dark bark dashes and a few twigs
        self.line([(x, y), (x + self.r.uniform(-2, 2), y - h)], 2.0, .3)
        for k in range(4): yy = y - h * (.2 + .2 * k); self.line([(x - 1.5, yy), (x + 2, yy + 1)], 1.6, .1)
        for s in (-1, 1): self.line([(x, y - h * .7), (x + s * 9, y - h * .9)], 1.2, .3)

    def pine(self, x, y, h=30, tilt=0.0):   # the painter's pine: a tall triangle with a trunk and a little shading; tilt lays it down
        c, sn = math.cos(tilt), math.sin(tilt)
        P = lambda dx, dy: (x + dx * c - dy * sn, y + dx * sn + dy * c)
        w = h * .32
        self.d.polygon([tuple(v * SS for v in P(-w, -h * .2)), tuple(v * SS for v in P(0, -h)), tuple(v * SS for v in P(w, -h * .2))], fill=(233, 220, 196, 255))
        self.line([P(-w, -h * .2), P(0, -h), P(w, -h * .2), P(-w, -h * .2)], 1.8, .3)
        self.line([P(0, -h * .2), P(0, 0)], 1.8, .1)
        for k in range(3): self.line([P(w * .1, -h * (.32 + k * .16)), P(w * (.55 - k * .14), -h * (.27 + k * .16))], 1.1, .1)

    def bale(self, x, y, r=9):   # a hay wheel seen from the side: circle with a spiral
        self.d.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), fill=(233, 220, 196, 255))
        self.ellipse(x, y, r, r, 2.0)
        pts = [(x + math.cos(a / 3) * r * a / 22, y + math.sin(a / 3) * r * a / 22) for a in range(1, 20)]
        self.line(pts, 1.2, .2)

    def stone(self, x, y, r=4):
        self.d.ellipse(((x - r) * SS, (y - r * .7) * SS, (x + r) * SS, (y + r * .7) * SS), fill=(233, 220, 196, 255))
        self.ellipse(x, y, r, r * .7, 1.5)

    def onto(self, im):
        small = self.layer.resize(im.size, Image.LANCZOS)
        im.paste(small, (0, 0), small)
        return im


def clean(im, boxes, lines=(), ticks=()):
    """Lift drawings out of the painting and mend what ran under them (all in map px):
    boxes  - areas to clear; each is filled with the paper around it (a wide median: ink lines vanish, the paper's tone
             stays) plus a clean patch of the paper's own grain, feathered in
    lines  - (x0, y0, x1, y1, width): ink lines redrawn across the cleared areas (road edges, rails, banks), measured
             from where the same line runs just outside the box
    ticks  - (x0, y0, x1, y1, n, length): n short ties across a line (rails)"""
    import numpy as np, cv2
    rgb = np.asarray(im.convert("RGB")).copy()
    paper = cv2.GaussianBlur(cv2.medianBlur(rgb, 91), (0, 0), 8)   # wide and soft: no dark ink-shadow left behind
    mask = np.zeros(rgb.shape[:2], np.float32)
    for x0, y0, x1, y1 in boxes:
        mask[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = 1
    rng = np.random.default_rng(5)   # the paper's grain: fine noise, never borrowed (a borrowed patch can carry ink)
    grain = cv2.GaussianBlur(rng.normal(0, 5, rgb.shape[:2]).astype(np.float32), (0, 0), 1.2)[..., None]
    paper = np.clip(paper.astype(np.float32) + grain, 0, 255)
    mask = cv2.GaussianBlur(mask, (0, 0), 2.5)[..., None]
    out = (rgb * (1 - mask) + paper * mask).astype(np.uint8)
    res = Image.fromarray(out).convert("RGBA")
    p = Pen(*res.size, seed=77); r = 1 / SS
    for x0, y0, x1, y1, w in lines: p.line([(x0, y0), (x1, y1)], w, .3)
    for x0, y0, x1, y1, n, L in ticks:
        dx, dy = x1 - x0, y1 - y0; d = math.hypot(dx, dy); nx, ny = -dy / d, dx / d
        for k in range(n):
            t = (k + .5) / n; cx, cy = x0 + dx * t, y0 + dy * t
            p.line([(cx - nx * L, cy - ny * L), (cx + nx * L, cy + ny * L)], .9, .1)
    return p.onto(res)


ROAD = lambda xa, xb, ya, slope: [(xa, ya + o, xb, ya + o + slope * (xb - xa), 3) for o in (0, 11, 22)]
LEMON_CLEAN = dict(
    boxes=[(1606, 1078, 1672, 1160),   # a box across the road into the centre
           (1702, 1162, 1781, 1211),   # another, where the same road meets the triangle
           (2320, 1262, 2442, 1376),   # a car and its hanging fixture on the rail line east of town
           (1979, 1426, 2030, 1468),   # a box on the start of the dashed path
           (1720, 1426, 1786, 1493),   # a box straddling the river bank
           (2088, 1460, 2186, 1522)],  # another
    lines=ROAD(1596, 1680, 1085, .64) + ROAD(1690, 1792, 1145, .64) +
          [(2316, 1285, 2456, 1289, 2), (2316, 1296, 2456, 1300, 2),   # the two rails
           (1708, 1406, 1800, 1402, 3), (1708, 1443, 1800, 1439, 2), (1708, 1511, 1800, 1507, 3),   # rail, bank, river edge
           (2080, 1430, 2200, 1462, 3), (2078, 1513, 2222, 1571, 3),
           (1990, 1432, 2000, 1446, 4), (2008, 1454, 2018, 1468, 4)] +                               # the path's dashes
          [(x, y, x + 22, y + 1, 2) for x, y in ((1726, 1462), (1752, 1478), (1734, 1494), (2096, 1484), (2128, 1500), (2156, 1488), (2112, 1520))],   # river hatching
    ticks=[(2316, 1290, 2456, 1294, 9, 7)])   # ties every ~15 px, as hers


def lemon(im):
    im = clean(im, **LEMON_CLEAN)
    """The Linney: a hidden reedy bog-pond near Sherwin's home, west of the mountain stream (map units x3)."""
    p = Pen(*im.size, seed=38)
    cx, cy = 808, 922
    p.ellipse(cx, cy, 56, 26, 2.2, gaps=4)
    p.water(cx, cy, 56, 26, rows=4)
    for x, y, n in ((752, 930, 3), (846, 908, 4), (796, 952, 3)): p.reeds(x, y, n, h=20)
    for x, y in ((736, 908), (870, 928), (826, 960), (770, 896)): p.tuft(x, y)
    # Mrs. Lady's farm: old motel cabins jumbled in the corn of the western meadows, no road to it
    fx, fy = 566, 1228
    for i in range(16):
        p.corn(fx - 90 + i * 12 + p.r.uniform(-3, 3), fy + 18 + p.r.uniform(-4, 4), p.r.uniform(26, 34))
    for x, y in ((fx - 40, fy - 2), (fx + 2, fy - 10), (fx + 44, fy + 2)): p.cabin(x, y)
    for i in range(10):
        p.corn(fx - 70 + i * 15 + p.r.uniform(-3, 3), fy + 40 + p.r.uniform(-4, 4), p.r.uniform(22, 30))

    # (Lemon Park is Muse's own green triangle at the centre, where the roads ring it beside the bridge: AMV 35; nothing to draw)

    # The Maccaw Meadows: threshed farmland below the mountain path, hay wheels toppled about, a rock wall along the edge (AMV 33)
    mx, my = 1215, 1010
    for i in range(150):   # stubble: short slanted strokes scattered over the field
        x, y = mx + p.r.uniform(-165, 165), my + p.r.uniform(-50, 50)
        L = p.r.uniform(5, 9); p.line([(x, y), (x + L * .35, y - L)], 1.1, .2)
    for x, y in ((mx - 100, my - 18), (mx - 40, my + 14), (mx + 30, my - 24), (mx + 98, my + 10), (mx - 2, my - 46), (mx + 142, my - 32), (mx - 140, my + 22)): p.bale(x, y, p.r.uniform(9, 12))
    x = mx - 175   # the rock wall: two courses of uneven fieldstones
    while x < mx + 180:
        w = p.r.uniform(7, 12); y = my + 66 + math.sin(x / 40) * 4
        p.stone(x, y, w * .6); p.stone(x + w * .5, y - 6, w * .45) if p.r.random() < .7 else None; x += w + p.r.uniform(1, 4)

    # Sherwin's snack-park, a mile down the Marked Mountain road: the stream from behind the cabin pools into ice;
    # a collapsed trailer under pine boughs, birches about (AMV 30)
    sx, sy = 742, 826
    p.line([(sx - 70, sy - 120), (sx - 52, sy - 80), (sx - 40, sy - 40), (sx - 26, sy - 14)], 1.8, 1.4)   # the stream coming down
    p.line([(sx - 56, sy - 122), (sx - 38, sy - 82), (sx - 26, sy - 42), (sx - 12, sy - 16)], 1.8, 1.4)
    p.ellipse(sx, sy, 46, 18, 2.2, gaps=5); p.water(sx, sy, 46, 18, rows=2)
    for k in range(2): p.ellipse(sx - 8 + k * 16, sy + 1, 12, 5, 1.0, wob=.2)                # skate loops
    tx, ty = sx + 74, sy - 2
    p.d.polygon([((tx - 22) * SS, (ty + 8) * SS), ((tx + 22) * SS, (ty + 9) * SS), ((tx + 19) * SS, (ty - 5) * SS), ((tx - 19) * SS, (ty - 8) * SS)], fill=(233, 220, 196, 255))
    p.line([(tx - 22, ty + 8), (tx + 22, ty + 9), (tx + 19, ty - 5), (tx + 1, ty - 1), (tx - 19, ty - 8), (tx - 22, ty + 8)], 2.0)
    for k in range(4): p.pine(tx - 18 + k * 12, ty - 3, 11, tilt=p.r.uniform(-.5, .5))
    for x, y in ((sx - 70, sy + 10), (sx + 40, sy + 30), (sx + 112, sy + 18)): p.birch(x, y, 26)

    # the rock by the birch stand: 20 yards past the mailbox, halfway down the mountain road (AMV 26)
    rx, ry = 1068, 846
    p.stone(rx, ry, 14); p.stone(rx + 15, ry + 4, 8)
    for x in (rx + 32, rx + 46, rx + 62): p.birch(x, ry + 6, p.r.uniform(36, 46))
    p.d.rectangle(((rx - 34) * SS, (ry - 20) * SS, (rx - 30) * SS, (ry + 6) * SS), fill=(46, 25, 16, 255))   # the mailbox on its post
    p.d.rounded_rectangle(((rx - 42) * SS, (ry - 30) * SS, (rx - 22) * SS, (ry - 18) * SS), radius=4 * SS, fill=(46, 25, 16, 255))

    # the abandoned trailer by the road at the north edge of town, on the way to Minishing Lake (AMV 27)
    tx, ty = 1950, 588
    p.d.rounded_rectangle(((tx - 46) * SS, (ty - 26) * SS, (tx + 46) * SS, ty * SS), radius=8 * SS, fill=(233, 220, 196, 255))
    p.d.rounded_rectangle(((tx - 46) * SS, (ty - 26) * SS, (tx + 46) * SS, ty * SS), radius=8 * SS, outline=(46, 25, 16, 255), width=int(2.4 * SS))
    for wx in (tx - 34, tx + 12): p.line([(wx, ty - 18), (wx + 14, ty - 18), (wx + 14, ty - 9), (wx, ty - 9), (wx, ty - 18)], 1.4)
    p.line([(tx - 8, ty), (tx - 8, ty - 18), (tx + 2, ty - 18), (tx + 2, ty)], 1.4)          # its door
    p.line([(tx - 60, ty + 10), (tx + 64, ty + 7)], 1.6, .6)                                 # the road beside it
    for x in (tx - 36, tx + 34): p.stone(x, ty + 3, 4)                                           # blocks under it

    # the Beasley orchard: across the Lemon Bridge from the centre, rows of fruit trees down a valley (AMV 35)
    ox, oy = 1560, 1700
    for row in range(3):
        for k in range(5): p.tree(ox + k * 40 + row * 12, oy + row * 32, 12)
    im = p.onto(im)
    import map_stamps as MS   # Muse's own drawings, cut from her other maps
    MS.put(im, "manor", (1968, 1788), width=132)       # the library, across the bridge (AMV 34)
    MS.put(im, "barn-long", (2868, 1836), width=140)   # the depot, beyond the trestle by the river (AMV 34)
    return im


EDITS = {"lemon": lemon}
PINS = {"lemon": {"the-linney": [269, 315], "mrs-ladys-farm": [189, 412],   # map units: where the new drawings are
                  "lemon-park": [650, 418], "maccaw-meadows": [405, 340], "sherwins-snack-park": [247, 278],
                  "the-rock-by-the-birch-stand": [356, 284], "the-abandoned-trailer": [650, 196], "beasley-orchard": [545, 592],
                  "lemon-library": [656, 596], "lemon-train-depot": [956, 612], "the-town-square": [812, 404],
                  "lemon-post-office": [767, 420], "the-local-high-school": [930, 416]}}   # no St. Patrick's: One Fell Swoop's city, not Lemon


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.endswith(".png"): continue
        im = Image.open(os.path.join(src, f)).convert("RGB")
        k = f[4:-4]
        if k in EDITS: im = EDITS[k](im.convert("RGBA")).convert("RGB")
        im.save(os.path.join(dst, f))
        print(f, "edited" if k in EDITS else "copied")


def test():
    im = Image.new("RGBA", (300, 200), (233, 220, 196, 255))
    p = Pen(300, 200, 1); p.ellipse(150, 100, 60, 30, 3); p.onto(im)
    dark = sum(1 for px in im.getdata() if px[0] < 120)
    assert 200 < dark < 4000, dark   # an outline, not nothing and not a blob
    print("ok")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main(sys.argv[1], sys.argv[2])
