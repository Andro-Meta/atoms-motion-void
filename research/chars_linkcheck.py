"""Done-check: every [[target]] in wiki2/pages resolves to a page id, page name, aka, AMV n or episode id."""
import glob, json, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); PAGES = os.path.join(HERE, "wiki2", "pages")
ids, names = set(), {}
eps = set()
for e in json.load(open(os.path.join(HERE, "..", "assets", "episodes.json"), encoding="utf-8"))["episodes"]:
    eps.add("amv_" + e["id"][4:])
    if e["n"]: eps.add("AMV %d" % e["n"])
texts = {}
for p in glob.glob(os.path.join(PAGES, "*.md")):
    pid = os.path.basename(p)[:-3]; t = open(p, encoding="utf-8").read(); texts[pid] = t
    ids.add(pid)
    fm = re.match(r"^---\n(.*?)\n---", t, re.S)
    if fm:
        for line in fm.group(1).split("\n"):
            if line.startswith("name: "): names[line[6:].strip().strip('"').lower()] = pid
            if line.startswith("aka: "):
                try:
                    for a in json.loads(line[5:]): names[a.lower()] = pid
                except Exception: pass
broken = collections.Counter(); where = collections.defaultdict(list)
for pid, t in texts.items():
    for m in re.finditer(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", t):
        x = m.group(1).strip()
        ok = x in ids or x in eps or x.lower() in names or x.lower() in ids
        m2 = re.match(r"AMV (\d+)$", x)
        if m2 and ("AMV %d" % int(m2.group(1))) in eps: ok = True
        if not ok:
            broken[x] += 1; where[x].append(pid)
print("targets checked; broken:", sum(broken.values()), "distinct:", len(broken))
for x, n in broken.most_common(60): print("  %3d  [[%s]]  in %s" % (n, x, ", ".join(sorted(set(where[x]))[:4])))
