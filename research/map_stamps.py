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
    im = Image.open(os.path.join(MAPS, "map-%s.png" % m)).convert("RGB").crop((x0, y0, x1, y1))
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
    for rect in ERASE.get(name, ()):   # stray bits of neighbouring drawings inside the box (in the cut's own pixels)
        ImageDraw.Draw(a).rectangle(rect, fill=0)
    edge = Image.new("L", im.size, 0); ImageDraw.Draw(edge).rectangle((6, 6, im.width - 7, im.height - 7), fill=255)
    a = ImageChops.multiply(a, edge.filter(ImageFilter.GaussianBlur(4)))   # no hard box edge where a cut runs through a line
    washm = sat.point(lambda v: 0 if v < 6 else min(255, (v - 6) * 24))   # coloured washes keep their colour; all else is ink
    out = Image.composite(im, Image.new("RGB", im.size, (46, 27, 18)), washm); out.putalpha(a)
    if trim:
        b = a.point(lambda v: 255 if v > 40 else 0).getbbox()
        if b: out = out.crop((max(0, b[0] - 4), max(0, b[1] - 4), min(im.width, b[2] + 4), min(im.height, b[3] + 4)))
    return out


HLINES = {}   # (rows to strip a dashed border from; the big Lemon range is no longer used)   # rows (within the cut) of a dashed border to strip

ERASE = {"tower": [(0, 0, 13, 70), (112, 0, 124, 70), (86, 34, 124, 52)],   # corners of Muse's street-block outlines
         "fort": [(0, 118, 44, 160), (16, 0, 40, 30)],
         "manor": [(128, 0, 145, 150)]}                       # the street-block line beside the hospital       # a piece of the old route line
_cache = {}
def stamp(name):
    if name not in _cache: _cache[name] = cut(name, trim=name not in ("waves", "forest"))
    return _cache[name]


def put(canvas, name, foot, width=None, scale=None, flip=False):
    """lay a stamp so its bottom centre is at foot (pixels); width in pixels or a scale factor"""
    s = stamp(name)
    if flip: s = s.transpose(Image.FLIP_LEFT_RIGHT)
    k = width / s.width if width else (scale or 1)
    if k != 1: s = s.resize((max(1, int(s.width * k)), max(1, int(s.height * k))), Image.LANCZOS)
    canvas.alpha_composite(s, (int(foot[0] - s.width / 2), int(foot[1] - s.height)))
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
