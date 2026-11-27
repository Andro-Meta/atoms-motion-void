"""Find names spelled two ways across the transcripts (research/fixed): every capitalised word or phrase that is
close to, but not exactly, a known name (research/names.json canonicals + the wiki's character/place/thing pages).
usage: python research/names_check.py            -> report of suspects (research/names_report.json)
       python research/names_check.py --apply    -> also rewrite research/fixed with names.json's rules (names.fix)
Exit 1 if any listed variant (names.json) is still in the transcripts. Self-check: --test"""
import difflib, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names
HERE = os.path.dirname(os.path.abspath(__file__))
STOP = set("""The A An And But Or If So Then When Where What Who Why How I I'm I'd I've My Our Your His Her Its Their This That These
Those There Here Yes No Oh Well Mr Mrs Miss Dr Saint St Sir Lady Lord God Old New Little Great Big Good Bad One Two Three
Four Five Six Seven Eight Nine Ten Mister Uncle Aunt Captain Father Mother""".split())

def known():
    out = {}
    for n in json.load(open(os.path.join(HERE, "names.json"), encoding="utf-8"))["names"]: out[n["canonical"]] = "names.json"
    for f in glob.glob(os.path.join(HERE, "wiki2", "pages", "*.md")):
        t = open(f, encoding="utf-8").read()
        if not re.search(r"^type:\s*(character|place|thing|organisation|story)\b", t, re.M): continue
        m = re.search(r"^name:\s*(.*)$", t, re.M)
        if m: out.setdefault(m.group(1).strip().strip('"'), os.path.basename(f))
    return {k: v for k, v in out.items() if len(re.sub(r"[^A-Za-z]", "", k)) >= 4}

JOIN = {"of", "the", "and", "in", "de", "la", "von", "van", "from", "on"}

def phrases(text, n):
    """Runs of n capitalised words (small joiners allowed) inside one clause: never across punctuation."""
    for clause in re.split(r"[.,;:!?\"“”()\[\]—…/]|\s-\s|\n", text):
        w = re.findall(r"[A-Za-z][\w'’-]*", clause)
        for i in range(len(w) - n + 1):
            g = w[i:i + n]
            if g[0] in STOP or not g[0][0].isupper() or not g[-1][0].isupper(): continue
            if all(x[0].isupper() or x.lower() in JOIN for x in g): yield " ".join(g)

def key(s):
    s = re.sub(r"['’]s|s['’]", "", s)   # Branson's, Pennbennies' -> the name itself
    return re.sub(r"[^a-z]", "", s.lower())

def suspects(texts, canon):
    found = {}
    ckeys = {key(x) for x in canon}
    for c in canon:
        n = len(c.split()); kc = key(c)
        for name, text in texts.items():
            for p in set(phrases(text, n)):
                kp = key(p)
                if kp == kc or kp == kc + "s" or kc == kp + "s" or p in canon or key(p) in ckeys or len(kp) < 4: continue
                if kp[:1] != kc[:1] and kp[-2:] != kc[-2:]: continue   # cheap gate: same start or same ending
                r = difflib.SequenceMatcher(None, kp, kc).ratio()
                if r >= (0.84 if len(kc) < 8 else 0.8):
                    f = found.setdefault((c, p), {"canonical": c, "variant": p, "ratio": round(r, 2), "count": 0, "where": []})
                    k = len(re.findall(re.escape(p), text)); f["count"] += k; f["where"].append(name)
    return sorted(found.values(), key=lambda x: (-x["ratio"], x["canonical"]))

def listed_left(texts):
    left = []
    for pat, canon in names.RULES:
        for name, text in texts.items():
            for m in pat.finditer(text):
                if m.group(0) != canon: left.append((name, m.group(0), canon))
    return left

def main(apply):
    files = sorted(glob.glob(os.path.join(HERE, "fixed", "*.txt")))
    if apply:
        n = 0
        for f in files:
            s = open(f, encoding="utf-8").read(); head, body = s.split("\n", 3)[:3], s.split("\n", 3)[3]
            nb = names.fix(body)
            if nb != body: open(f, "w", encoding="utf-8", newline="\n").write("\n".join(head) + "\n" + nb); n += 1
        print("rewrote %d transcripts with the name rules" % n)
    texts = {os.path.basename(f)[:-4]: open(f, encoding="utf-8").read().split("\n", 3)[3] for f in files}
    canon = known()
    sus = suspects(texts, canon)
    okp = os.path.join(HERE, "names_ok.json")   # pairs already reviewed by hand
    if os.path.exists(okp):
        seen = {tuple(x) for x in json.load(open(okp, encoding="utf-8"))["pairs"]}
        sus = [x for x in sus if (x["canonical"], x["variant"]) not in seen]
    json.dump(sus, open(os.path.join(HERE, "names_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    left = listed_left(texts)
    print("%d known names; %d look-alike spellings to review (names_report.json); %d listed misspellings still in transcripts" % (len(canon), len(sus), len(left)))
    for s in sus: print("  %-28s <- %-28s %d× %s" % (s["canonical"], s["variant"], s["count"], ", ".join(sorted(set(s["where"])))[:60]))
    for l in left[:20]: print("  LEFT", l)
    return 1 if left else 0

def test():
    t = {"x": "We climbed Market Mountain. Later Marked Mountain glowed. Harvey Porter waved."}
    s = suspects(t, {"Marked Mountain": "", "Harvey Porter": ""})
    assert [(x["canonical"], x["variant"]) for x in s] == [("Marked Mountain", "Market Mountain")], s
    print("ok")

if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else main("--apply" in sys.argv))
