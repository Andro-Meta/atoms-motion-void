"""Merge research/entities/*.json into one index and list what has no wiki page yet.
usage: python research/entity_gaps.py  -> research/entities_index.json (all) and research/entity_gaps.json (no page)"""
import glob, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
key = lambda s: re.sub(r"^(the|mr|mrs|miss|dr|captain|old) ", "", re.sub(r"[^a-z0-9 ]", "", s.lower()).strip())

def pages():
    out = {}
    for f in glob.glob(os.path.join(HERE, "wiki2", "pages", "*.md")):
        t = open(f, encoding="utf-8").read(); pid = os.path.basename(f)[:-3]
        names = [pid.replace("-", " ")]
        m = re.search(r"^name:\s*(.*)$", t, re.M); names += [m.group(1)] if m else []
        a = re.search(r"^aka:\s*\[(.*)\]", t, re.M); names += [x.strip(" \"'") for x in a.group(1).split('",')] if a else []
        for n in names: out[key(n)] = pid
    return out

def merge():
    idx = {}
    for f in sorted(glob.glob(os.path.join(HERE, "entities", "[!_]*.json"))):
        ep = os.path.basename(f)[:-5]
        for e in json.load(open(f, encoding="utf-8")):
            ks = [key(e["name"])] + [key(a) for a in e.get("aka", [])]
            hit = next((idx[k] for k in ks if k in idx), None)
            if hit is None:
                hit = {"name": e["name"], "type": e.get("type"), "aka": set(), "eps": {}, "notes": []}
            hit["aka"] |= set([e["name"]] + e.get("aka", [])); hit["eps"][ep] = e.get("times", [])[:3]
            if e.get("note"): hit["notes"].append("%s: %s" % (ep, e["note"]))
            for k in ks: idx[k] = hit
    uniq = {id(v): v for v in idx.values()}.values()
    return sorted(uniq, key=lambda v: (-len(v["eps"]), v["name"]))

if __name__ == "__main__":
    P = pages(); allx = merge(); gaps = []
    for v in allx:
        v["page"] = next((P[key(a)] for a in v["aka"] if key(a) in P), None)
        v["aka"] = sorted(v["aka"])
        if not v["page"]: gaps.append(v)
    json.dump(allx, open(os.path.join(HERE, "entities_index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(gaps, open(os.path.join(HERE, "entity_gaps.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    print("entities", len(allx), "with page", len(allx) - len(gaps), "no page", len(gaps))
    print(Counter(g["type"] for g in gaps))
    print("no page, 2+ shows:", [g["name"] for g in gaps if len(g["eps"]) >= 2][:80])
