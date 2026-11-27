"""Check the re-listen merge: every original line is still there, in order, at its timestamp; a line may change only
if it contained [unclear] and every other word of it survives in order; new lines may only appear inside a silent gap
that relisten/<name>.json listed. usage: python research/relisten_check.py [baseline_dir]   (default fixed_prerelisten -> fixed)"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
W = lambda s: re.findall(r"[a-z0-9']+", s.lower())

def rows(text):
    return [(m.group(1), m.group(2)) for m in re.finditer(r"^\[(\d+:\d\d)\]\s*(.*)$", text, re.M)]

def secs(ts):
    m, s = ts.split(":"); return int(m) * 60 + int(s)

def subseq(small, big):
    it = iter(big); return all(w in it for w in small)

def check(before, after, gaps):
    a, b = rows(before), rows(after)
    if before.splitlines()[:2] != after.splitlines()[:2]: return "header changed"
    j = 0
    for ts, text in a:
        while j < len(b) and b[j][0] != ts:
            if not any(g0 <= secs(b[j][0]) <= g1 for g0, g1 in gaps): return "unexpected line %s %r" % (b[j][0], b[j][1][:60])
            j += 1
        if j == len(b): return "line %s missing" % ts
        new = b[j][1]
        if new != text:
            if "[unclear]" not in text: return "line %s changed" % ts
            if not subseq([w for w in W(text.replace("[unclear]", " ")) if w != "unclear"], W(new)): return "line %s lost words" % ts
            if len(W(new)) - len(W(text)) > 25: return "line %s grew too much" % ts
        j += 1
    for k in range(j, len(b)):
        if not any(g0 <= secs(b[k][0]) <= g1 for g0, g1 in gaps): return "unexpected trailing line %s" % b[k][0]
    return None

if __name__ == "__main__":
    g = [(100, 160)]
    assert check("t\nb\n\n[01:00] a [unclear] c\n[03:00] d", "t\nb\n\n[01:00] a bee c\n[02:00] new words\n[03:00] d", g) is None
    assert check("t\nb\n\n[01:00] a b c", "t\nb\n\n[01:00] a x c", g) == "line 01:00 changed"
    assert check("t\nb\n\n[01:00] a [unclear] c\n[05:00] d", "t\nb\n\n[01:00] a bee\n[05:00] d", g) == "line 01:00 lost words"
    assert check("t\nb\n\n[01:00] a\n[05:00] d", "t\nb\n\n[01:00] a\n[04:00] sneaky\n[05:00] d", g).startswith("unexpected")
    bad = 0
    base = sys.argv[1] if len(sys.argv) > 1 else "fixed_prerelisten"   # baseline folder to compare research/fixed against
    for f in sorted(glob.glob(os.path.join(HERE, base, "*.txt"))):
        n = os.path.basename(f)[:-4]
        jf = os.path.join(HERE, "relisten", n + ".json")
        gaps = [(r["start"], r["end"]) for r in (json.load(open(jf, encoding="utf-8")) if os.path.exists(jf) else []) if r["kind"] == "gap"]
        err = check(open(f, encoding="utf-8").read(), open(os.path.join(HERE, "fixed", n + ".txt"), encoding="utf-8").read(), gaps)
        if err: bad += 1; print("BAD", n, err)
    print("all OK" if not bad else "%d bad" % bad); sys.exit(1 if bad else 0)
