"""Check that repunctuation changed only punctuation and capitals: same timestamps, same words in the same order.
usage: python research/punct_check.py   (compares research/fixed_prepunct/*.txt with research/fixed/*.txt)"""
import glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))

def words(text):
    return re.findall(r"[a-z0-9]+", re.sub(r"^\[[^\]]*\]", "", text, flags=re.M).lower())

def stamps(text):
    return re.findall(r"^\[[^\]]*\]", text, re.M)

def check(before, after):
    return stamps(before) == stamps(after) and words(before) == words(after)

if __name__ == "__main__":
    assert check("[00:01] the cat sat\n[00:02] on the mat", "[00:01] The cat sat\n[00:02] on the mat.")
    assert not check("[00:01] the cat sat", "[00:01] The dog sat.")
    bad = 0
    for b in sorted(glob.glob(os.path.join(HERE, "fixed_prepunct", "*.txt"))):
        a = os.path.join(HERE, "fixed", os.path.basename(b))
        ok = check(open(b, encoding="utf-8").read(), open(a, encoding="utf-8").read())
        bad += not ok
        print(("OK  " if ok else "BAD ") + os.path.basename(b))
    sys.exit(1 if bad else 0)
