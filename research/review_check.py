"""Audit a review pass: compare research/fixed_preholes/<f> (before) with research/fixed/<f> (after).
Checks header lines kept, timestamps in order, every old timestamp kept; lists each word-level change with its time.
usage: python research/review_check.py [file ...]   (-q: one summary line per file)"""
import difflib, glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
STAMP = re.compile(r"^\[(\d+):(\d\d)\]\s?(.*)$")

def rows(text):
    out = []
    for l in text.splitlines()[3:]:
        m = STAMP.match(l)
        if m: out.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3)))
    return out

def words(R):
    return [(t, w) for t, s in R for w in re.findall(r"[A-Za-z0-9']+", s.replace("’", "'"))]

def audit(before, after):
    problems = []
    if before.splitlines()[:2] != after.splitlines()[:2]: problems.append("header changed")
    A, B = rows(before), rows(after)
    tb = [t for t, _ in B]
    if tb != sorted(tb): problems.append("timestamps out of order")
    missing = sorted(set(t for t, _ in A) - set(tb))
    if missing: problems.append("timestamps dropped: %d" % len(missing))
    wa, wb = words(A), words(B)
    sm = difflib.SequenceMatcher(None, [w.lower() for _, w in wa], [w.lower() for _, w in wb], autojunk=False)
    changes = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal": continue
        t = wb[j1][0] if j1 < j2 else wa[i1][0]
        changes.append((t, " ".join(w for _, w in wa[i1:i2]), " ".join(w for _, w in wb[j1:j2])))
    return problems, changes, len(wa)

if __name__ == "__main__":
    a, b = "T\nB\n\n[00:01] the cat sat\n[00:05] on the mat\n", "T\nB\n\n[00:01] The cat sat\n[00:03] down\n[00:05] on the rug.\n"
    p, c, _ = audit(a, b)
    assert p == [] and c == [(3, "", "down"), (5, "mat", "rug")], (p, c)
    assert audit(a, "T\nB\n\n[00:01] the cat\n")[0] == ["timestamps dropped: 1"]
    q = "-q" in sys.argv
    files = [x for x in sys.argv[1:] if x != "-q"] or [os.path.basename(f) for f in sorted(glob.glob(os.path.join(HERE, "fixed", "*.txt")))]
    bad = 0
    for f in files:
        f = os.path.basename(f)
        p, c, n = audit(open(os.path.join(HERE, "fixed_preholes", f), encoding="utf-8").read(), open(os.path.join(HERE, "fixed", f), encoding="utf-8").read())
        bad += bool(p)
        changed = sum(max(len(x.split()), len(y.split())) for _, x, y in c)
        print("%s %-50s %4d edits, %5d of %6d words  %s" % ("BAD" if p else "OK ", f, len(c), changed, n, "; ".join(p)))
        if not q:
            for t, x, y in c: print("    [%02d:%02d] %r -> %r" % (t // 60, t % 60, x, y))
    sys.exit(1 if bad else 0)
