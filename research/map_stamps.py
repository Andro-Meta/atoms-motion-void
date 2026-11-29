"""Drawings cut out of Muse's painted maps (redesign-brief/maps-edited/maps, 3000 px wide), to build new maps in the same
hand: each stamp is lifted off its parchment (ink -> alpha, by how much darker than the local paper a pixel is), so it
can be laid on any paper. Boxes are in the 3000-px map (half-size previews x 2), then trimmed to the ink.
usage: python research/map_stamps.py <out folder>   (writes every stamp and a contact sheet, to check the cuts)"""
import os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MAPS = os.path.join(HERE, "..", "..", "redesign-brief", "muse-maps-v3", "maps")   # Muse's originals, never our redrawn maps

STAMPS = {   # name: (map, x0, y0, x1, y1)
    # Lemon
    "mountains":   ("lemon", 290, 0, 1290, 700),
    "hills":       ("lemon", 80, 1045, 438, 1205),
    "castle":      ("lemon", 2660, 590, 2980, 780),
    "church":      ("lemon", 2420, 1080, 2580, 1230),
    "chapel":      ("lemon", 2560, 1460, 2690, 1620),
    "log-cabin":   ("lemon", 2020, 380, 2140, 470),
    "barn-long":   ("lemon", 1440, 1270, 1620, 1360),
    "farm":        ("lemon", 740, 1400, 1010, 1490),
    "mill":        ("lemon", 760, 1750, 1160, 1980),
    "pines":       ("lemon", 1200, 320, 1490, 550),
    "pines-2":     ("lemon", 2300, 330, 2680, 620),
    # Washington Street (boyhood)
    "big-house":   ("boyhood", 550, 550, 850, 780),
    "house":       ("boyhood", 310, 870, 430, 980),
    "house-2":     ("boyhood", 1110, 870, 1230, 980),
    "gothic":      ("boyhood", 2080, 710, 2270, 990),
    "forest":      ("boyhood", 0, 1560, 3000, 2100),
    "forest-l":    ("boyhood", 0, 1560, 1140, 2100),     # the woods' left third: no clearing in it
    "blue-house":  ("boyhood", 1376, 760, 1580, 992),    # No. 57: the blue house, its tree and bird feeder
    "pond-birch":  ("boyhood", 464, 280, 780, 490),      # the pond with the great birch at its centre
    "creek":       ("boyhood", 0, 1336, 3000, 1480),
    # Elsewhere
    "lighthouse":  ("elsewhere", 280, 950, 480, 1070),
    "radio-tower": ("elsewhere", 2150, 390, 2230, 550),
    "dock-boat":   ("elsewhere", 2100, 1910, 2330, 1990),
    "barns":       ("elsewhere", 1310, 1690, 1500, 1780),
    "oak-pines":   ("elsewhere", 1400, 1700, 1770, 2020),
    "waves":       ("elsewhere", 1120, 760, 1800, 1120),
    "cabin":       ("elsewhere", 1030, 1610, 1110, 1680),
    # the world
    "capitol":     ("world", 410, 320, 530, 420),
    "fort-world":  ("world", 1010, 80, 1150, 160),
    "palm-island": ("world", 80, 750, 320, 880),
    "water-tower": ("world", 540, 420, 600, 510),
    # the City (Muse's)
    "tower":       ("city", 928, 690, 1052, 985),
    "theatre":     ("city", 1472, 770, 1742, 985),
    "manor":       ("city", 462, 1448, 600, 1586),
    "cottage":     ("city", 480, 910, 580, 990),
    "cottage-2":   ("city", 950, 1820, 1050, 1910),
    "tall-pines":  ("city", 1460, 1600, 1680, 1890),
    "pine-lake":   ("city", 20, 60, 588, 610),
    "cliff":       ("city", 1740, 0, 2560, 1050),
    # the Far North (Muse's)
    "fort":        ("north", 1500, 1310, 1680, 1470),
    "shack":       ("north", 1640, 670, 1810, 800),
    "dome":        ("north", 1900, 440, 2140, 600),
    "ice-stones":  ("north", 2190, 640, 2360, 860),
}


def paper_of(im):
    """the paper behind the ink: a wide median, so lines vanish and only the paper's own tone is left"""
    small = im.convert("L").resize((im.width // 6 or 1, im.height // 6 or 1), Image.BILINEAR)
    return small.filter(ImageFilter.RankFilter(9, 56)).filter(ImageFilter.GaussianBlur(3)).resize(im.size, Image.BILINEAR)   # the 70th percentile nearby: the paper, not its brightest fleck


def cut(name, trim=True):
    """-> RGBA: the drawing's own colours, alpha = how much darker than its paper (paper -> transparent)"""
    m, x0, y0, x1, y1 = STAMPS[name]
    src = Image.open(os.path.join(MAPS, "map-%s.png" % m)).convert("RGB")
    P = 0 if name in WHOLE else PAD   # cut with a margin, so a drawing touching its box keeps its outline
    X0, Y0, X1, Y1 = max(0, x0 - P), max(0, y0 - P), min(src.width, x1 + P), min(src.height, y1 + P)
    im = src.crop((X0, Y0, X1, Y1)); ox, oy = x0 - X0, y0 - Y0
    g = im.convert("L")
    a = ImageChops.subtract(paper_of(im), g).point(lambda v: 0 if v < 22 else min(255, (v - 22) * 5))   # faint paper differences stay clear
    r_, g_, b_ = im.split()
    sat = ImageChops.lighter(ImageChops.subtract(b_, r_), ImageChops.subtract(g_, r_))   # blue water / green park rise above red; cream paper never does
    a = ImageChops.lighter(a, sat.point(lambda v: 0 if v < 6 else min(210, (v - 6) * 14)))
    for y0, y1 in HLINES.get(name, ()):   # a straight border line drawn through the drawing: drop its horizontal dashes only
        px = a.load(); W = a.width
        for y in range(y0, y1 + 1):
            x = 0
            while x < W:
                if px[x, y] > 60:
                    e = x
                    while e < W and px[e, y] > 60: e += 1
                    if e - x >= 8 and all(px[min(W - 1, (x + e) // 2), yy] < 60 for yy in (y0 - 6, y1 + 6)):
                        for xx in range(x, e):
                            for yy in range(y0, y1 + 1): px[xx, yy] = 0
                    x = e
                x += 1
    for rect in ERASE.get(name, ()):   # stray bits of neighbouring drawings inside the box (in the box's own pixels)
        ImageDraw.Draw(a).rectangle((rect[0] + ox, rect[1] + oy, rect[2] + ox, rect[3] + oy), fill=0)
    if P:   # keep only the ink shapes that reach into the box itself: neighbours in the margin go, our own outline stays whole
        import numpy as np
        from scipy import ndimage
        A = np.asarray(a); lab, n = ndimage.label(A > 40)
        core = lab[oy:oy + (y1 - y0), ox:ox + (x1 - x0)]
        ids = np.unique(core[core > 0])
        inner = np.zeros_like(lab, bool); inner[oy:oy + (y1 - y0), ox:ox + (x1 - x0)] = True
        sizes = ndimage.sum(np.ones_like(lab), lab, ids); outside = ndimage.sum(~inner, lab, ids)
        ids = [i for i, sz, out_ in zip(ids, sizes, outside) if out_ == 0 or sz >= FRAG]   # a small shape cut by the box edge is a neighbour's fragment
        keep = np.isin(lab, ids)
        keep = ndimage.binary_dilation(keep, iterations=3)   # with their soft anti-aliased rims
        clip = np.zeros_like(keep); g_ = GROW.get(name, 8)   # ...but only a little past the box: lines joined to it (driveways, streets) stop
        clip[max(0, oy - g_):oy + (y1 - y0) + g_, max(0, ox - g_):ox + (x1 - x0) + g_] = True
        keep &= clip
        a = Image.fromarray((A * keep).astype("uint8"))
    washm = sat.point(lambda v: 0 if v < 6 else min(255, (v - 6) * 24))   # coloured washes keep their colour; all else is ink
    out = Image.composite(im, Image.new("RGB", im.size, (46, 27, 18)), washm); out.putalpha(a)
    if trim:
        b = a.point(lambda v: 255 if v > 40 else 0).getbbox()
        if b: out = out.crop((max(0, b[0] - 4), max(0, b[1] - 4), min(im.width, b[2] + 4), min(im.height, b[3] + 4)))
    fix = POST.get(name)
    if fix and trim:   # strays read off the finished cut-out (its own pixels): rectangles and straight lines to lift out
        al = out.split()[3]; d = ImageDraw.Draw(al)
        for r in fix.get("rects", ()): d.rectangle(r, fill=0)
        for (ax, ay, bx, by, w) in fix.get("lines", ()): d.line((ax, ay, bx, by), fill=0, width=w)
        out.putalpha(al)
        b = al.point(lambda v: 255 if v > 40 else 0).getbbox()   # trimmed again to what is left
        if b: out = out.crop((max(0, b[0] - 4), max(0, b[1] - 4), min(out.width, b[2] + 4), min(out.height, b[3] + 4)))
    return out


PAD = 16
FRAG = 260   # px: ink shapes smaller than this that cross a box edge are dropped
POST = {"theatre": {"rects": [(186, 0, 280, 57), (178, 0, 186, 28), (256, 96, 280, 221), (0, 209, 280, 221)]},
        "pond-birch": {"rects": [(55, 0, 105, 17), (295, 0, 334, 24), (0, 48, 26, 104)]},   # pine bits round the pond (measured)
        "manor": {"rects": [(136, 64, 150, 150), (137, 0, 150, 57)]},   # the street-block line beside it
        "water-tower": {"rects": [(0, 52, 22, 102), (0, 84, 84, 102), (68, 56, 84, 84)]},             # the street grid at its feet
        "castle": {"rects": [(0, 0, 30, 30), (258, 184, 292, 214), (296, 184, 312, 198)]},   # a stray stroke, a pine tip, a speck
        "dock-boat": {"rects": [(0, 0, 242, 50), (0, 0, 128, 104), (138, 30, 172, 50), (112, 48, 139, 71)]},               # the boat alone: Grave's ship in open water
        "capitol": {"lines": [(15, 3, 48, 31, 6), (47, 48, 47, 94, 3), (50, 30, 51, 52, 5), (53, 104, 56, 119, 5)]}}   # an old route line (re-measured on the current cut)
GROW = {"house": 3, "house-2": 3, "tower": 1, "theatre": 1, "fort": 1, "shack": 2, "manor": 2, "blue-house": 2}   # how far past its box a drawing may reach (default 8): these sit right on their driveways
WHOLE = {"waves", "forest", "forest-l", "creek", "mountains"}   # textures and wide strips: cut exactly to the box
HLINES = {}   # (rows to strip a dashed border from; the big Lemon range is no longer used)   # rows (within the cut) of a dashed border to strip

ERASE = {"tower": [(0, 0, 13, 70), (112, 0, 124, 70), (86, 34, 124, 52)],   # corners of Muse's street-block outlines
         "fort": [(0, 118, 44, 160), (16, 0, 40, 30)],
         }                       # the street-block line beside the hospital       # a piece of the old route line
_cache = {}
def stamp(name):
    if name not in _cache: _cache[name] = cut(name, trim=name not in ("waves", "forest"))
    return _cache[name]


def put(canvas, name, foot, width=None, scale=None, flip=False, backing=None):
    """lay a stamp so its bottom centre is at foot (pixels); width in pixels or a scale factor. backing: a colour to
    fill the drawing's silhouette with first, so lines underneath (coasts, cracks) don't show through it"""
    s = stamp(name)
    if flip: s = s.transpose(Image.FLIP_LEFT_RIGHT)
    k = width / s.width if width else (scale or 1)
    if k != 1: s = s.resize((max(1, int(s.width * k)), max(1, int(s.height * k))), Image.LANCZOS)
    at = (int(foot[0] - s.width / 2), int(foot[1] - s.height))
    if backing:
        import numpy as np
        from scipy import ndimage
        A = np.asarray(s.split()[3]) > 50
        sil = ndimage.binary_fill_holes(ndimage.binary_closing(A, iterations=max(2, s.width // 25)))
        sil = ndimage.binary_dilation(sil, iterations=2)
        back = Image.new("RGBA", s.size, tuple(backing[:3]) + (255,)); back.putalpha(Image.fromarray((sil * 255).astype("uint8")))
        canvas.alpha_composite(back, at)
    canvas.alpha_composite(s, at)
    return s.size


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    tiles = []
    for n in STAMPS:
        s = stamp(n); s.save(os.path.join(out, n + ".png"))
        t = Image.new("RGBA", (260, 230), (233, 220, 196, 255)); s2 = s.copy(); s2.thumbnail((250, 200))
        t.alpha_composite(s2, ((260 - s2.width) // 2, (200 - s2.height) // 2)); ImageDraw.Draw(t).text((4, 212), n, fill=(0, 0, 0, 255))
        tiles.append(t)
    cols = 7; sheet = Image.new("RGB", (cols * 260, ((len(tiles) + cols - 1) // cols) * 230), "white")
    for i, t in enumerate(tiles): sheet.paste(t.convert("RGB"), ((i % cols) * 260, (i // cols) * 230))
    sheet.save(os.path.join(out, "_sheet.png")); print(len(tiles), "stamps")


# ---- single trees, lifted out of Muse's Washington Street forest, for planting woods one tree at a time ----
_trees = None
def trees():
    """-> [(RGBA ink, L silhouette)] for each whole, lone pine in the forest (touching pairs and fragments skipped)"""
    global _trees
    if _trees is not None: return _trees
    import numpy as np
    from scipy import ndimage
    full = cut("forest", trim=False)
    A = np.asarray(full.split()[3]); lab, n = ndimage.label(A > 40)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if not (34 <= h <= 90 and .35 < w / h < .85): continue   # one upright pine, not a pair or a twig
        m = lab[sl] == i
        y0, y1, x0, x1 = max(0, sl[0].start - 2), sl[0].stop + 2, max(0, sl[1].start - 2), sl[1].stop + 2
        ink = full.crop((x0, y0, x1, y1)); a = np.asarray(ink.split()[3]).copy()
        mm = np.zeros_like(a, bool); mm[sl[0].start - y0:sl[0].start - y0 + h, sl[1].start - x0:sl[1].start - x0 + w] = m
        mm = ndimage.binary_dilation(mm, iterations=2); a[~mm] = 0
        ink.putalpha(Image.fromarray(a))
        sil = ndimage.binary_fill_holes(ndimage.binary_closing(mm, iterations=4))   # the tree's shape, to hide what's behind it
        out.append((ink, Image.fromarray((sil * 255).astype("uint8"))))
    _trees = out
    return out


def plant(canvas, foot, height, k=0):
    """one pine standing at foot (px), height px tall: paper fill first (so it hides the trees behind), then its ink"""
    ink, sil = trees()[k % len(trees())]
    s = height / ink.height
    ink = ink.resize((max(1, int(ink.width * s)), max(1, int(height))), Image.LANCZOS)
    sil = sil.resize(ink.size, Image.LANCZOS)
    x, y = int(foot[0] - ink.width / 2), int(foot[1] - ink.height)
    paper = Image.new("RGBA", ink.size, (233, 220, 196, 255)); paper.putalpha(sil)
    canvas.alpha_composite(paper, (x, y)); canvas.alpha_composite(ink, (x, y))
