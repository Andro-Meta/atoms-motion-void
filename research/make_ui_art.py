"""The redesign's art, from Muse's hand-back (redesign brief, round 1) into the app, the wiki and the web version.

  ui/*.png      -> assets/wiki/ui/*.webp        (textures, banners, compass, cartouche; the wiki, app and website share them)
  ui/*.svg      -> assets/wiki/ui/*.svg         (corners, divider, pin, nav icons for the web)
                -> src/res/drawable/*.xml       (nav icons and the gold corner as Android vector drawables)
  places/*.png  -> assets/wiki/places/<id>.webp (1200 x 800, the place pictures)
  wiki fonts    -> assets/fonts/*.ttf           (Android screens can't load .woff2)
Each also goes to research/wiki/ for the desktop preview. One-time per hand-back; the outputs are committed.
usage: python research/make_ui_art.py <muse folder>      self-check: python research/make_ui_art.py --test
"""
import os, re, shutil, sys
from xml.etree import ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, "..")
SVG = "{http://www.w3.org/2000/svg}"


def to_vector(svg_text, name):
    """A plain SVG (path / rect / circle, stroke attrs on a <g>) as an Android <vector>. currentColor -> white (tinted in code)."""
    root = ET.fromstring(svg_text)
    vb = [float(v) for v in root.get("viewBox").split()]
    out = []
    def walk(el, inh):
        st = dict(inh)
        for k in ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "opacity"):
            if el.get(k) is not None: st[k] = el.get(k)
        tag = el.tag.replace(SVG, "")
        d = None
        if tag == "path": d = el.get("d")
        elif tag == "circle":
            cx, cy, r = (float(el.get(a)) for a in ("cx", "cy", "r"))
            d = "M%g %ga%g %g 0 1 1 %g 0a%g %g 0 1 1 %g 0Z" % (cx - r, cy, r, r, 2 * r, r, r, -2 * r)
        elif tag == "rect":
            x, y, w, h = (float(el.get(a)) for a in ("x", "y", "width", "height")); rx = float(el.get("rx", 0))
            d = ("M%g %gh%gq%g 0 %g %gv%gq0 %g %g %gh%gq%g 0 %g %gv%gq0 %g %g %gZ" %
                 (x + rx, y, w - 2 * rx, rx, rx, rx, h - 2 * rx, rx, -rx, rx, -(w - 2 * rx), -rx, -rx, -rx, -(h - 2 * rx), -rx, rx, -rx))
        if d:
            col = lambda c: "#00000000" if c in (None, "none") else "#FFFFFFFF" if c == "currentColor" else "#FF" + c.lstrip("#").upper()
            a = ['android:pathData="%s"' % " ".join(d.split())]
            a.append('android:fillColor="%s"' % col(st.get("fill", "#000000")))
            if st.get("stroke") not in (None, "none"):
                a += ['android:strokeColor="%s"' % col(st["stroke"]), 'android:strokeWidth="%s"' % st.get("stroke-width", "1")]
                if st.get("stroke-linecap"): a.append('android:strokeLineCap="%s"' % st["stroke-linecap"])
                if st.get("stroke-linejoin"): a.append('android:strokeLineJoin="%s"' % st["stroke-linejoin"])
            if st.get("opacity"): a += ['android:fillAlpha="%s"' % st["opacity"], 'android:strokeAlpha="%s"' % st["opacity"]]
            out.append("  <path " + " ".join(a) + "/>")
        for ch in el: walk(ch, st)
    walk(root, {"fill": "#000000"})
    w, h = vb[2], vb[3]; dpw = 24 if name.startswith("nav_") else 48
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!-- %s: from the redesign art (make_ui_art.py) -->\n'
            '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="%ddp" android:height="%ddp" '
            'android:viewportWidth="%g" android:viewportHeight="%g">\n%s\n</vector>\n') % (name, dpw, round(dpw * h / w), w, h, "\n".join(out))


def main(src):
    from PIL import Image
    from fontTools.ttLib import TTFont
    ui, places = os.path.join(APP, "assets", "wiki", "ui"), os.path.join(APP, "assets", "wiki", "places")
    prev_ui, prev_pl = os.path.join(HERE, "wiki", "ui"), os.path.join(HERE, "wiki", "places")
    for d in (ui, places, prev_ui, prev_pl): os.makedirs(d, exist_ok=True)
    total = 0
    for f in sorted(os.listdir(os.path.join(src, "ui"))):
        p = os.path.join(src, "ui", f); stem = f.rsplit(".", 1)[0]
        if f.endswith(".png"):
            im = Image.open(p); im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
            if stem.startswith("banner-") or stem in ("wood-strip", "torn-edge"): im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)   # 1600 px covers a 2560 tablet at its banner width
            if stem == "torn-edge":   # the web's side rail runs it down its right side
                for d in (ui, prev_ui): im.rotate(-90, expand=True).save(os.path.join(d, "torn-edge-v.webp"), "WEBP", quality=82, method=6)
            lossless = stem == "paper-dark"   # its grain is a few levels deep: lossy WebP flattens it
            for d in (ui, prev_ui): im.save(os.path.join(d, stem + ".webp"), "WEBP", quality=82, method=6, lossless=lossless)
            total += os.path.getsize(os.path.join(ui, stem + ".webp"))
        elif f.endswith(".svg"):
            t = open(p, encoding="utf-8").read()
            for d in (ui, prev_ui): open(os.path.join(d, f), "w", encoding="utf-8", newline="\n").write(t)
            if stem == "gold-corner":   # the four corners for CSS frames (the wiki and the web version)
                inner = t[t.index(">", t.index("<svg")) + 1:t.rindex("</svg>")]
                for nm, tf in (("tl", ""), ("tr", "translate(96 0) scale(-1 1)"), ("bl", "translate(0 96) scale(1 -1)"), ("br", "translate(96 96) scale(-1 -1)")):
                    for d in (ui, prev_ui): open(os.path.join(d, "corner-%s.svg" % nm), "w", encoding="utf-8", newline="\n").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><g transform="%s">%s</g></svg>' % (tf, inner))
            name = stem.replace("-", "_")
            if stem.startswith("nav-") or stem == "gold-corner":
                open(os.path.join(APP, "src", "res", "drawable", name + ".xml"), "w", encoding="utf-8", newline="\n").write(to_vector(t, name))
    for f in sorted(os.listdir(os.path.join(src, "places"))):
        im = Image.open(os.path.join(src, "places", f)).convert("RGB").resize(PIC_SIZE, Image.LANCZOS)
        for d in (places, prev_pl): im.save(os.path.join(d, f.rsplit(".", 1)[0] + ".webp"), "WEBP", quality=PIC_Q, method=6)
        total += os.path.getsize(os.path.join(places, f.rsplit(".", 1)[0] + ".webp"))
    fonts = os.path.join(APP, "assets", "fonts"); os.makedirs(fonts, exist_ok=True)
    for w2, ttf in (("SpecialElite-4", "SpecialElite.ttf"), ("Literata-3", "Literata.ttf"), ("Literata-2", "Literata-Italic.ttf"), ("IBMPlexMono-0", "IBMPlexMono.ttf"), ("IBMPlexMono-1", "IBMPlexMono-Medium.ttf")):
        f = TTFont(os.path.join(APP, "assets", "wiki", "fonts", w2 + ".woff2")); f.flavor = None; f.save(os.path.join(fonts, ttf))
        total += os.path.getsize(os.path.join(fonts, ttf))
    print("art: %d KB into the app (ui, places, fonts)" % (total // 1024))


def test():
    v = to_vector('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><g fill="none" stroke="currentColor" stroke-width="5"><circle cx="42" cy="42" r="26"/><rect x="12" y="58" width="16" height="26" rx="7"/></g></svg>', "nav_x")
    assert v.count("<path ") == 2 and 'strokeColor="#FFFFFFFF"' in v and 'fillColor="#00000000"' in v and 'viewportWidth="96"' in v, v
    assert "M16 42a26 26 0 1 1 52 0a26 26 0 1 1 -52 0Z" in v, v   # the circle as two arcs
    print("ok")


def maps(src):
    """the painted maps (maps/map-<id>.png, 3000 px) -> assets/wiki/maps/map-<id>.webp; the wiki lays its live pins on them"""
    from PIL import Image
    out, prev = os.path.join(APP, "assets", "wiki", "maps"), os.path.join(HERE, "wiki", "maps")
    for d in (out, prev): os.makedirs(d, exist_ok=True)
    tot = 0
    for f in sorted(os.listdir(os.path.join(src, "maps"))):
        if not f.endswith(".png") or f == "map-world-globe.png": continue
        im = Image.open(os.path.join(src, "maps", f)).convert("RGB")
        for d in (out, prev): im.save(os.path.join(d, f[:-4] + ".webp"), "WEBP", quality=76, method=6)
        tot += os.path.getsize(os.path.join(out, f[:-4] + ".webp"))
    print("maps: %d KB" % (tot // 1024))
    globe(src)


def globe(src):
    """the atlas's globe (research/map_world.py globe): its picture -> assets/wiki/globe.js, as a data: URL inside a script,
    since the globe reads the picture's pixels back off a canvas and a picture from file:// (the app, the website's zip)
    taints the canvas; and the landmark drawings that stand on it -> assets/wiki/globe/<name>.webp, sizes in globe.js"""
    import base64, io, json
    from PIL import Image
    tex, sd = os.path.join(src, "maps", "map-world-globe.png"), os.path.join(src, "globe-sprites")
    if not os.path.exists(tex): return
    buf = io.BytesIO(); Image.open(tex).convert("RGB").save(buf, "WEBP", quality=80, method=6)
    meta = json.load(open(os.path.join(sd, "sprites.json"), encoding="utf-8"))
    js = "window.GLOBE = " + json.dumps({"tex": "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode(), "sprites": meta}, separators=(",", ":")) + ";\n"
    for d in (os.path.join(APP, "assets", "wiki"), os.path.join(HERE, "wiki")):
        open(os.path.join(d, "globe.js"), "w", encoding="utf-8", newline="\n").write(js)
        os.makedirs(os.path.join(d, "globe"), exist_ok=True)
        for n in meta: Image.open(os.path.join(sd, n + ".png")).save(os.path.join(d, "globe", n + ".webp"), "WEBP", quality=88, method=6)
    print("globe: %d KB picture, %d landmarks" % (len(js) // 1024, len(meta)))


# page pictures: the painters' full 1200 x 800, sharp on tablets and dense phones (840 px q72 was 9.7 MB for 109; this ~16)
PIC_SIZE, PIC_Q = (1200, 800), 66


def pictures(folder):
    """more page pictures (e.g. Muse's things/*.png, named by page id) -> assets/wiki/places/<id>.webp beside the place
    pictures: any page with a picture there shows it (page, Wander, thumbnails). usage: --pictures <folder>"""
    from PIL import Image
    out, prev = os.path.join(APP, "assets", "wiki", "places"), os.path.join(HERE, "wiki", "places")
    n = tot = 0
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".png"): continue
        im = Image.open(os.path.join(folder, f)).convert("RGB").resize(PIC_SIZE, Image.LANCZOS)   # same size and quality as the places
        for d in (out, prev): im.save(os.path.join(d, f.rsplit(".", 1)[0] + ".webp"), "WEBP", quality=PIC_Q, method=6)
        n += 1; tot += os.path.getsize(os.path.join(out, f.rsplit(".", 1)[0] + ".webp"))
    print("pictures: %d, %d KB" % (n, tot // 1024))


if __name__ == "__main__":
    test() if "--test" in sys.argv else maps(sys.argv[2]) if sys.argv[1] == "--maps" else pictures(sys.argv[2]) if sys.argv[1] == "--pictures" else main(sys.argv[1])
