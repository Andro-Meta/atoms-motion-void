"""Every quoted passage (4+ words) on a page must appear in the transcripts of that page's episodes.
usage: python research/chars_quotecheck.py [page ids...]   (default: all character pages)"""
import glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
N = lambda s: re.sub(r"[^a-z0-9 ]+", " ", re.sub(r"[’'`]", "", s.lower())).split()

def fixed(ep):
    m = re.match(r"amv_(\d+)$", ep)
    names = [ep] + (["AMV%02d" % int(m.group(1)), "AMV%d" % int(m.group(1))] if m else [])   # both spellings exist in fixed/
    p = next((x for x in (os.path.join(HERE, "fixed", n + ".txt") for n in names) if os.path.exists(x)), "")
    return " ".join(N(re.sub(r"\[\d+:\d\d\]", " ", open(p, encoding="utf-8").read()))) if os.path.exists(p) else ""

def quotes(body):
    """Quoted passages, pairing quote marks within one line only (a stray mark can't swallow a paragraph)."""
    body = body.replace("“", '"').replace("”", '"')
    return [seg for line in body.split("\n") if line.count('"') % 2 == 0 for seg in line.split('"')[1::2]]

def main(only):
    bad = total = 0
    for f in sorted(glob.glob(os.path.join(HERE, "wiki2", "pages", "*.md"))):
        t = open(f, encoding="utf-8").read(); pid = os.path.basename(f)[:-3]
        if only and pid not in only: continue
        if not only and "type: character" not in t.split("---")[1]: continue
        eps = re.search(r"^episodes: \[(.*)\]$", t, re.M); eps = [e.strip() for e in eps.group(1).split(",")] if eps else []
        text = " " + " ".join(fixed(e) for e in eps) + " "
        for q in quotes(t.split("---", 2)[2]):
            parts = [N(x) for x in re.split(r"\.\.\.|…|�", q)]   # "a ... b": check each piece
            if sum(map(len, parts)) < 4 or "[[" in q or "(" in q or q.strip().startswith("||"): continue
            total += 1
            if any(w and " " + " ".join(w) + " " not in text for w in parts): bad += 1; print('%s: "%s"' % (pid, q[:90]))
    print("quotes checked:", total, "not found:", bad)

if __name__ == "__main__":
    assert quotes('a "one two" b "three"\nodd " line') == ["one two", "three"]
    main(sys.argv[1:])
