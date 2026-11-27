"""Does each cited minute say what the sentence before it claims? For every "(mm:ss" citation on a page, the sentence's
longer words (6+ letters) are looked for in that episode's transcript lines from 20 s before to 40 s after.
A citation passes when at least 2 of them (or all, if fewer) are there. Prints the pass rate per page, worst first.
usage: python research/chars_citecheck.py [page ids...]   (default: the pages rewritten in the character pass)"""
import os, re, sys
from chars_quotecheck import HERE

def lines(ep):
    m = re.match(r"amv_(\d+)$", ep)
    for n in [ep] + (["AMV%02d" % int(m.group(1)), "AMV%d" % int(m.group(1))] if m else []):
        p = os.path.join(HERE, "fixed", n + ".txt")
        if os.path.exists(p):
            return [(int(a) * 60 + int(b), t.lower()) for a, b, t in re.findall(r"^\[(\d+):(\d\d)\]\s?(.*)$", open(p, encoding="utf-8").read(), re.M)]
    return []

def check(pid):
    t = open(os.path.join(HERE, "wiki2", "pages", pid + ".md"), encoding="utf-8").read()
    head, body = t.split("---", 2)[1:]
    eps = re.search(r"^episodes: \[(.*)\]$", head, re.M); eps = [e.strip() for e in eps.group(1).split(",")] if eps else []
    cur = eps[0] if eps else None; ok = n = 0; bad = []
    for sent in re.split(r"(?<=[.;])\s+|\n", body):
        for m in re.finditer(r"\[\[(AMV \d+|amv_\w+)", sent):
            cur = "amv_" + m.group(1)[4:] if m.group(1).startswith("AMV") else m.group(1)
        for c in re.finditer(r"(\d+):(\d\d)", sent):
            if not cur: continue
            at = int(c.group(1)) * 60 + int(c.group(2))
            words = {w for w in re.findall(r"[a-z]{6,}", re.sub(r"\[\[[^\]]*\]\]", " ", sent[:c.start()]).lower())}
            near = " ".join(x for s, x in lines(cur) if at - 20 <= s <= at + 40)
            if not words or not near: continue
            n += 1
            if sum(w in near for w in words) >= min(2, len(words)): ok += 1
            else: bad.append("%s %s: %s" % (cur, c.group(0), sent[:110]))
    return ok, n, bad

if __name__ == "__main__":
    ids = sys.argv[1:] or [l.split("(")[0].strip() for l in []]
    if not ids:   # the 40 pages rewritten in the character pass, from the progress log
        log = open(os.path.join(HERE, "chars_progress.md"), encoding="utf-8").read()
        ids = sorted({x for b in re.findall(r"Batch \d \(([^)]*)\)|Batch 1 \(10 thinnest\): ([^.]*)", log) for part in b for x in re.findall(r"[a-z0-9-]{3,}", part)
                      if os.path.exists(os.path.join(HERE, "wiki2", "pages", x + ".md"))})
    res = sorted(((check(i), i) for i in ids), key=lambda r: r[0][0] / max(1, r[0][1]))
    for (ok, n, bad), i in res: print("%-38s %d/%d" % (i, ok, n))
    print("total %d/%d" % (sum(r[0][0] for r in res), sum(r[0][1] for r in res)))
    for (ok, n, bad), i in res[:4]:
        for b in bad[:3]: print("  ", i, "|", b)
