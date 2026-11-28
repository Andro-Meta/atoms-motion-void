"""Wiki portraits: research/portraits/<page-id>.(webp|png|jpg) -> assets/wiki/portraits/<page-id>.webp,
a square crop (research/portraits/focus.json says where the face is) at 360 px, WebP quality 80: sharp in a 120 px circle
on a 3x phone screen, about 15-30 KB each. Run before bundle_wiki.py. Self-check: python research/make_portraits.py --test"""
import json, shutil, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, DST = os.path.join(HERE, "portraits"), os.path.join(HERE, "..", "assets", "wiki", "portraits")
SIZE, Q = 360, 80
FULL, FULL_Q = 1000, 72   # the whole painting, uncropped, for the wiki's picture viewer (portraits-full/, ~45 KB each)
FULL_DIRS = [os.path.join(HERE, "..", "assets", "wiki", "portraits-full"), os.path.join(HERE, "wiki", "portraits-full")]

def crop_box(w, h, focus):
    """[cx, cy, size] as fractions of the width -> a square (l, t, r, b) inside the image."""
    cx, cy, s = focus if focus else (.5, .5, min(w, h) / w)
    side = min(int(s * w), w, h)
    l = min(max(0, int(cx * w - side / 2)), w - side)
    t = min(max(0, int(cy * w - side / 2)), h - side)
    return l, t, l + side, t + side

def main():
    focus = json.load(open(os.path.join(SRC, "focus.json"), encoding="utf-8")) if os.path.exists(os.path.join(SRC, "focus.json")) else {}
    os.makedirs(DST, exist_ok=True)
    done = []
    for f in sorted(os.listdir(SRC)):
        pid, ext = os.path.splitext(f)
        if ext.lower() not in (".webp", ".png", ".jpg", ".jpeg"): continue
        im = Image.open(os.path.join(SRC, f)).convert("RGB")
        big = im.copy(); big.thumbnail((FULL, FULL), Image.LANCZOS)
        for d in FULL_DIRS: os.makedirs(d, exist_ok=True); big.save(os.path.join(d, pid + ".webp"), "WEBP", quality=FULL_Q, method=6)
        im = im.crop(crop_box(im.width, im.height, focus.get(pid))).resize((SIZE, SIZE), Image.LANCZOS)
        out = os.path.join(DST, pid + ".webp")
        im.save(out, "WEBP", quality=Q, method=6)
        os.makedirs(os.path.join(HERE, "wiki", "portraits"), exist_ok=True)   # the desktop preview serves research/wiki
        im.save(os.path.join(HERE, "wiki", "portraits", pid + ".webp"), "WEBP", quality=Q, method=6)
        done.append(pid)
        print("%s: %d KB" % (pid, os.path.getsize(out) // 1024))
    for alias, who in focus.get("_same", {}).items():   # a page for another name of someone pictured shows their portrait
        if who in done:
            for d in [DST, os.path.join(HERE, "wiki", "portraits")] + FULL_DIRS: shutil.copyfile(os.path.join(d, who + ".webp"), os.path.join(d, alias + ".webp"))
            done.append(alias)
    for d in [DST] + FULL_DIRS:   # a portrait whose source was removed goes too
        for f in os.listdir(d):
            if f[:-5] not in done: os.remove(os.path.join(d, f))
    json.dump(sorted(done), open(os.path.join(HERE, "portraits.json"), "w"))
    return done

if __name__ == "__main__":
    if "--test" in sys.argv:
        assert crop_box(1600, 1600, None) == (0, 0, 1600, 1600)
        assert crop_box(1600, 1600, [.5, .3, .5]) == (400, 80, 1200, 880)
        assert crop_box(1600, 900, [.9, .9, .9]) == (700, 0, 1600, 900)   # kept inside the image
        print("ok")
    else: main()
