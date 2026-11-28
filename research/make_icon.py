"""The app and website icon ("The Plank": gold uncial "amv" on burnt wood) from research/icon.svg, rendered by headless
Chrome (it draws the Uncial Antiqua font from Google Fonts), then sized with Pillow:
  src/res/mipmap-*/ic_launcher.png       the whole design (launchers before Android 8)
  src/res/mipmap-*/ic_launcher_bg.png    the adaptive layer: the design shrunk to the 72/108 part every launcher mask
                                         keeps, wood out to the edges (mipmap-anydpi-v26/ic_launcher.xml uses it)
  icon-512.png                           the website's tab and home-screen icon (make_web.py copies it to docs/)
usage: python research/make_icon.py"""
import os, re, subprocess, tempfile
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, "..")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
DPI = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
PAGE = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Uncial+Antiqua&display=block">'
        '<style>html,body{margin:0;background:#000}svg{display:block;width:1024px;height:1024px}</style>%s')


def adaptive(svg):
    """wood out to the edges; the vignette and lettering at 2/3 size, centred on the part the launcher shows"""
    head, body = svg.split("</defs>", 1)
    body = body.rsplit("</svg>", 1)[0]
    rects = re.findall(r'<rect width="512" height="512"[^>]*/>', body)
    assert len(rects) == 3, rects   # base colour, wood, vignette
    for r in rects: body = body.replace(r, "")
    vig = ('<radialGradient id="bVigA" gradientUnits="userSpaceOnUse" cx="256" cy="256" r="368">'   # the vignette, sized to the visible part
           '<stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".78"/></radialGradient>')
    return (head + vig + '</defs><rect width="512" height="512" fill="#5a1606"/><rect width="512" height="512" fill="url(#bWood)"/>'
            '<g transform="translate(256 256) scale(0.6667) translate(-256 -256)"><rect x="-256" y="-256" width="1024" height="1024" fill="url(#bVigA)"/>'
            + body + "</g></svg>")


def render(svg, out):
    with tempfile.TemporaryDirectory() as d:
        page = os.path.join(d, "icon.html")
        open(page, "w", encoding="utf-8").write(PAGE % svg)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1024,1024",
                        "--virtual-time-budget=8000", "--screenshot=" + out, "file:///" + page.replace("\\", "/")],
                       check=True, capture_output=True)
    im = Image.open(out).convert("RGB")
    assert im.size == (1024, 1024), im.size
    return im


def main():
    svg = open(os.path.join(HERE, "icon.svg"), encoding="utf-8").read()
    svg = re.sub(r'<svg [^>]*>', '<svg viewBox="0 0 512 512" xmlns="http://www.w3.org/2000/svg">', svg, count=1)
    with tempfile.TemporaryDirectory() as d:
        full, bg = render(svg, os.path.join(d, "full.png")), render(adaptive(svg), os.path.join(d, "bg.png"))
    full.resize((512, 512), Image.LANCZOS).save(os.path.join(APP, "icon-512.png"))
    for k, f in DPI.items():
        folder = os.path.join(APP, "src", "res", "mipmap-" + k)
        full.resize((round(48 * f),) * 2, Image.LANCZOS).save(os.path.join(folder, "ic_launcher.png"))
        bg.resize((round(108 * f),) * 2, Image.LANCZOS).save(os.path.join(folder, "ic_launcher_bg.png"))
    xml = os.path.join(APP, "src", "res", "mipmap-anydpi-v26")
    os.makedirs(xml, exist_ok=True)
    open(os.path.join(xml, "ic_launcher.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@mipmap/ic_launcher_bg"/>\n    <foreground android:drawable="@android:color/transparent"/>\n</adaptive-icon>\n')
    # the big gold letters must really be there: the centre band is mostly gold
    gold = sum(1 for r, g, b in full.resize((64, 64)).crop((16, 26, 48, 38)).get_flattened_data() if r > 180 and g > 120)
    assert gold > 110, "too little gold lettering in the centre (the old cover-art icon scores 75, this design ~146)"
    print("icon: 5 densities + adaptive layer + icon-512.png; gold px in centre:", gold)


if __name__ == "__main__":
    main()
