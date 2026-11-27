"""Put back every episode a page listed before the character pass (from the app bundle built at 14:03 on 26 Nov, kept as
chars_baseline.json), and its original `first`. Additions from the pass that survived the collision check stay.
usage: python research/chars_restore.py [--apply]"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(HERE, "chars_baseline.json")
if not os.path.exists(BASE):
    s = open(os.path.join(HERE, "..", "assets", "wiki", "data.js"), encoding="utf-8").read()
    old = json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))["pages"]
    json.dump({p["id"]: {"episodes": [e.replace("-", "_", 1) for e in p.get("episodes") or []],
                         "first": (p.get("first") or "").replace("-", "_", 1) or None} for p in old},
              open(BASE, "w", encoding="utf-8"), ensure_ascii=False)
base = json.load(open(BASE, encoding="utf-8")); changed = 0; restored = 0
for f in glob.glob(os.path.join(HERE, "wiki2", "pages", "*.md")):
    t = open(f, encoding="utf-8").read(); head, sep, body = t.partition("\n---\n")
    pid = re.search(r"^id: (.+)$", head, re.M).group(1).strip()
    if pid not in base: continue
    m = re.search(r"^episodes: \[(.*)\]$", head, re.M)
    now = [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []
    eps = base[pid]["episodes"] + [e for e in now if e not in base[pid]["episodes"]]
    restored += len([e for e in base[pid]["episodes"] if e not in now])
    new = re.sub(r"^episodes: \[.*\]$", "episodes: [%s]" % ", ".join(eps), head, flags=re.M) if m else head
    if base[pid]["first"]: new = re.sub(r"^first: .*$", "first: " + base[pid]["first"], new, flags=re.M)
    if new != head:
        changed += 1
        if "--apply" in sys.argv: open(f, "w", encoding="utf-8", newline="\n").write(new + sep + body)
print("pages changed:", changed, "episodes put back:", restored)
