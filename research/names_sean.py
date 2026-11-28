"""Cross-check our name spellings against what Sean Hurley himself wrote: the podcast feed's episode descriptions
(assets/episodes.json), every radioghost.com post and page, and the atomsmotion.com pages.
usage: python research/names_sean.py <folder with the downloaded site files>   -> research/names_sean.json
For every known name: how often Sean writes it exactly, and any near-spelling he uses instead."""
import difflib, glob, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names_check as C
HERE = os.path.dirname(os.path.abspath(__file__))

def sean_texts(folder):
    out = {}
    for f in glob.glob(os.path.join(folder, "*.json")):
        for p in json.load(open(f, encoding="utf-8")):
            t = html.unescape(re.sub(r"<[^>]+>", " ", p["title"]["rendered"] + ". " + p["content"]["rendered"]))
            out["radioghost.com/?p=%d" % p["id"]] = re.sub(r"\s+", " ", t)
    for f in glob.glob(os.path.join(folder, "am_*.htm")):
        raw = open(f, encoding="latin-1").read()
        t = html.unescape(re.sub(r"<script.*?</script\s*>|<style.*?</style\s*>", " ", raw, flags=re.S | re.I))
        out["atomsmotion.com/" + os.path.basename(f)[3:]] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
    for e in json.load(open(os.path.join(HERE, "..", "assets", "episodes.json"), encoding="utf-8"))["episodes"]:
        out["feed: " + e["title"]] = e["title"] + ". " + e["desc"]
    return out

def main(folder):
    S = sean_texts(folder)
    allsean = "\n".join(S.values())
    canon = C.known()
    report = []
    for c in sorted(canon):
        pat = re.compile(r"(?<![\w])" + re.escape(c).replace(r"\ ", r"\s+") + r"(?![\w])", re.I)
        exact = sum(len(pat.findall(t)) for t in S.values())
        near = {}
        n = len(c.split()); kc = C.key(c)
        for src, t in S.items():
            for p in set(C.phrases(t, n)):
                kp = C.key(p)
                if kp == kc or len(kp) < 4 or (kp[:1] != kc[:1] and kp[-2:] != kc[-2:]): continue
                if difflib.SequenceMatcher(None, kp, kc).ratio() >= (0.84 if len(kc) < 8 else 0.8):
                    near.setdefault(p, []).append(src)
        if exact or near:
            report.append({"name": c, "sean_writes_it": exact, "sean_writes_instead": {k: sorted(set(v))[:4] for k, v in near.items()}})
    json.dump(report, open(os.path.join(HERE, "names_sean.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    conf = [r for r in report if r["sean_writes_it"]]
    diff = [r for r in report if r["sean_writes_instead"]]
    print("%d known names; Sean writes %d of them exactly as we do; %d have a different spelling in Sean's writing" % (len(canon), len(conf), len(diff)))
    for r in diff: print("  %-28s ours %d×  Sean also/instead: %s" % (r["name"], r["sean_writes_it"], "; ".join("%s (%s)" % (k, v[0]) for k, v in r["sean_writes_instead"].items())[:160]))
    return S

if __name__ == "__main__":
    main(sys.argv[1])
