"""The browser version: docs/ (published by GitHub Pages) = web/index.html (the player) + the app's wiki, scripts and
episode list, and out/AtomsMotionVoid-web.zip, the same folder to unzip and open (index.html) with no server.
Run from amv-app:  python research/make_web.py"""
import json, os, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, ".."); DOCS = os.path.join(APP, "docs")

def main():
    for d in ("wiki", "scripts"):
        shutil.rmtree(os.path.join(DOCS, d), ignore_errors=True)   # Windows can leave the folder behind for a moment (a file still open)
        shutil.copytree(os.path.join(APP, "assets", d), os.path.join(DOCS, d), dirs_exist_ok=True)
        missing = [f for f in os.listdir(os.path.join(APP, "assets", d)) if not os.path.exists(os.path.join(DOCS, d, f))]
        assert not missing, "docs/%s incomplete: %s" % (d, missing[:5])
    for f in ("index.html", "extras.js"): shutil.copyfile(os.path.join(APP, "web", f), os.path.join(DOCS, f))
    for f in ("player.json", "wikilinks.json", "sound.json", "postcards.json", "music.json"): shutil.copyfile(os.path.join(APP, "assets", f), os.path.join(DOCS, f))
    # an https page can't play http audio: the shows only on atomsmotion.com (http) play from the Internet Archive's
    # https copy of the same file (research/web_audio.json; same byte size as Sean's, so the read-along still lines up)
    eps = json.load(open(os.path.join(APP, "assets", "episodes.json"), encoding="utf-8"))
    alt = json.load(open(os.path.join(HERE, "web_audio.json"), encoding="utf-8"))
    art = json.load(open(os.path.join(HERE, "web_art.json"), encoding="utf-8"))
    for e in eps["episodes"]:
        if e["id"] in alt: e["source"], e["audio"] = e["audio"], alt[e["id"]]
        e["art"] = art.get(e.get("art"), e.get("art"))   # the same for episode art on atomsmotion.com (research/web_art.json)
    json.dump(eps, open(os.path.join(DOCS, "episodes.json"), "w", encoding="utf-8"), ensure_ascii=False)
    wd = os.path.join(DOCS, "wiki", "data.js"); w = open(wd, encoding="utf-8").read()   # and in the wiki (its thumbnails)
    for k, v in art.items(): w = w.replace(json.dumps(k)[1:-1], v)
    open(wd, "w", encoding="utf-8", newline="\n").write(w)
    shutil.copyfile(os.path.join(APP, "icon-512.png"), os.path.join(DOCS, "icon.png"))
    s = open(os.path.join(APP, "assets", "wiki", "data.js"), encoding="utf-8").read()
    arcs = json.loads(s[s.index("{"):s.rindex("}") + 1])["arcs"]
    arcs = [{"name": a["name"], "note": a.get("note", ""), "parts": [p.replace("amv-", "amv:", 1) for p in a["parts"]]} for a in arcs]
    json.dump(arcs, open(os.path.join(DOCS, "arcs.json"), "w", encoding="utf-8"))
    json.dump({"name": "Atoms, Motion & the Void", "short_name": "AMV", "start_url": ".", "display": "standalone", "background_color": "#14110f",
               "theme_color": "#14110f", "icons": [{"src": "icon.png", "sizes": "512x512", "type": "image/png"}]}, open(os.path.join(DOCS, "manifest.json"), "w"))
    open(os.path.join(DOCS, ".nojekyll"), "w").close()   # serve folders as they are
    print("docs/: the web version")

if __name__ == "__main__":
    main()
