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


def lemon(im):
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

    # Lemon Park: the green lawn inside the town's rotary (AMV 35), with Owen's birch and park boulder and a bench (AMV 40)
    cx, cy = 2280, 1035
    for rx, ry in ((76, 50), (62, 38)): p.ellipse(cx, cy, rx, ry, 2.4, wob=.25)          # the rotary: a ring of road
    for a0 in (2.95, 1.75):                                                               # two streets leaving it, as double lines
        for d in (-.09, .09):
            a = a0 + d; p.line([(cx + math.cos(a) * 76, cy + math.sin(a) * 50), (cx + math.cos(a) * 150, cy + math.sin(a) * 100)], 2.2, 1.2)
    for x, y, r in ((cx - 26, cy + 6, 11), (cx + 24, cy + 2, 12), (cx - 2, cy - 4, 9)): p.tree(x, y, r)
    p.stone(cx + 2, cy + 22, 6)                                                           # the park boulder
    p.line([(cx - 34, cy + 22), (cx - 18, cy + 22)], 2.2); p.line([(cx - 32, cy + 22), (cx - 32, cy + 27)], 1.4); p.line([(cx - 20, cy + 22), (cx - 20, cy + 27)], 1.4)   # a bench
    for x, y in ((cx + 40, cy + 18), (cx - 46, cy - 8), (cx + 14, cy + 28)): p.tuft(x, y)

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

    # Sherwin's snack-park: a stream from the woods pools into a patch of ice; a collapsed trailer under pine boughs, birches about (AMV 30)
    sx, sy = 510, 1668
    for off in (0, 22):   # the stream, winding up from the woods into the pool and on into the river
        p.line([(sx + 50 + off, sy + 160), (sx + 34 + off, sy + 128), (sx + 52 + off, sy + 96), (sx + 30 + off, sy + 62), (sx + 26 + off, sy + 30)], 2.0, 1.6)
        p.line([(sx + 8 + off, sy - 26), (sx - 4 + off, sy - 60), (sx + 10 + off, sy - 92), (sx + 2 + off, sy - 116)], 2.0, 1.6)
    p.ellipse(sx + 6, sy, 80, 32, 2.4, gaps=6)                                               # the pool of ice
    p.water(sx + 6, sy, 80, 32, rows=3)
    for k in range(3): p.ellipse(sx - 14 + k * 20, sy + 2, 20, 8, 1.0, wob=.2)               # skate loops
    tx, ty = sx + 128, sy - 2                                                                # the trailer, sagging, roof caved in
    p.d.polygon([((tx - 34) * SS, (ty + 12) * SS), ((tx + 34) * SS, (ty + 14) * SS), ((tx + 30) * SS, (ty - 8) * SS), ((tx - 30) * SS, (ty - 12) * SS)], fill=(233, 220, 196, 255))
    p.line([(tx - 34, ty + 12), (tx + 34, ty + 14), (tx + 30, ty - 8), (tx + 2, ty - 2), (tx - 30, ty - 12), (tx - 34, ty + 12)], 2.4)
    p.line([(tx - 18, ty - 1), (tx - 8, ty - 1), (tx - 8, ty + 6), (tx - 18, ty + 6), (tx - 18, ty - 1)], 1.4)
    for k in range(5): p.pine(tx - 26 + k * 13, ty - 4, 16, tilt=p.r.uniform(-.5, .5))      # cut pine boughs heaped on it
    for x, y in ((sx - 74, sy - 22), (sx - 100, sy + 26), (sx + 96, sy + 44), (sx + 176, sy + 26), (sx - 44, sy + 56)): p.tree(x, y, p.r.uniform(7, 9))   # birches
    for x, y in ((sx - 130, sy + 70), (sx + 150, sy + 80), (sx + 210, sy - 10)): p.pine(x, y, 34)
    return p.onto(im)


EDITS = {"lemon": lemon}
PINS = {"lemon": {"the-linney": [269, 315], "mrs-ladys-farm": [189, 412],   # map units: where the new drawings are
                  "lemon-park": [760, 352], "maccaw-meadows": [405, 340], "sherwins-snack-park": [170, 556]}}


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
