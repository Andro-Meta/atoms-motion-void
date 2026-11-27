"""Collision rule (peer request). An episode counts for a character page only if, around one of the page's index
lines (the line itself or +-5 transcript lines), there is a strong term: the full name, a multi-word aka (parentheses
dropped), or the name of a related character page (sherwin-sleeves excluded). Single-word names alone do not count.
Usage: chars_collide.py [--apply]   -> sets chars_index.json 'accepted'; with --apply rewrites front matter
episodes/first and removes dropped episodes' bullets from '## Appearances'. Does not touch body prose."""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "wiki2", "pages")
APPLY = "--apply" in sys.argv
IDX_PATH = os.path.join(HERE, "chars_index.json")
data = json.load(open(IDX_PATH, encoding="utf-8"))
idx = data["characters"]

def ekey(ep):
    m = re.match(r"amv_(\d+)$", ep)
    return (0, int(m.group(1)), "") if m else (1, 0, ep)

def fmget(t):
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    return m.group(1) if m else ""

pages = {}
for p in glob.glob(os.path.join(PAGES, "*.md")):
    pid = os.path.basename(p)[:-3]
    t = open(p, encoding="utf-8").read()
    pages[pid] = t

def fm_field(pid, key):
    m = re.search(r"^%s: (.*)$" % key, fmget(pages[pid]), re.M)
    return m.group(1).strip() if m else ""

def fm_list(v):
    return [x.strip() for x in v.strip("[]").split(",") if x.strip()]

# episode raw lines for +-5 windows
RAW = {}
for f in glob.glob(os.path.join(HERE, "fixed", "*.txt")):
    stem = os.path.splitext(os.path.basename(f))[0]
    m = re.match(r"^AMV0*(\d+)$", stem, re.I)
    ep = "amv_%d" % int(m.group(1)) if m else stem.lower()
    RAW[ep] = [l.strip() for l in open(f, encoding="utf-8").read().split(chr(10))]

def clean(s):
    return re.sub(r"\s*\(.*?\)", "", s).strip().strip('"').lower()

def strong_terms(pid):
    terms = set()
    name = fm_field(pid, "name")
    cands = [name] + json.loads(fm_field(pid, "aka") or "[]")
    for c in cands:
        c = clean(c)
        if len(c.split()) >= 2: terms.add(c)
    for slug in fm_list(fm_field(pid, "related")):
        if slug in pages and slug != "sherwin-sleeves" and fm_field(slug, "type") == "character":
            n = clean(fm_field(slug, "name"))
            if n: terms.add(n)
    return terms

def line_passes(ep, text, terms):
    if any(t in text.lower() for t in terms): return True
    lines = RAW.get(ep, [])
    key = text.strip()
    pos = next((i for i, l in enumerate(lines) if key and key in l), None)
    if pos is None: return False
    win = " ".join(lines[max(0, pos - 5): pos + 6]).lower()
    return any(t in win for t in terms)

RESULT = {"evaluated": 0, "kept": 0, "removed": 0}
DROPPED = {}
EMPTY_KEPT = []
accepted = {}
for pid in sorted(idx):
    terms = strong_terms(pid)
    by_ep = {}
    for ep, ts, text in idx[pid]["lines"]:
        by_ep.setdefault(ep, []).append(text)
    keep, drop = [], []
    for ep in sorted(by_ep, key=ekey):
        RESULT["evaluated"] += 1
        if any(line_passes(ep, tx, terms) for tx in by_ep[ep]): keep.append(ep); RESULT["kept"] += 1
        else: drop.append(ep); RESULT["removed"] += 1
    if drop and not keep:
        EMPTY_KEPT.append(pid); keep, drop = sorted(by_ep, key=ekey), []
    accepted[pid] = keep
    if drop: DROPPED[pid] = drop
data["accepted"] = accepted
json.dump(data, open(IDX_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("episodes evaluated (index-linked, fm and index): %(evaluated)d  kept: %(kept)d  removed: %(removed)d" % RESULT)
print("pages kept whole (rule would leave no episode; needs your call):", ", ".join(EMPTY_KEPT))
print("pages affected:", len(DROPPED))
for pid, drop in sorted(DROPPED.items()): print("  %s: dropped %s" % (pid, ", ".join(drop)))

def apply_page(pid):
    path = os.path.join(PAGES, pid + ".md")
    t = pages[pid]
    m = re.match(r"^(---\n.*?\n---\n)(.*)$", t, re.S)
    fm, body = m.group(1), m.group(2)
    acc = sorted(accepted[pid], key=ekey)
    cur = fm_list(fm_field(pid, "episodes"))
    final = sorted(set(acc) | (set(cur) - set(idx[pid] and {e for e, _, _ in idx[pid]["lines"]} or set())), key=ekey)
    if final:
        fm = re.sub(r"^episodes: \[.*\]$", "episodes: [%s]" % ", ".join(final), fm, count=1, flags=re.M)
        fm = re.sub(r"^first: .*$", "first: %s" % final[0], fm, count=1, flags=re.M)
    drop = set(DROPPED.get(pid, []))
    if drop and "## Appearances" in body:
        head, rest = body.split("## Appearances", 1)
        sec_end = re.search(r"\n## ", rest)
        sec, after = (rest[:sec_end.start()], rest[sec_end.start():]) if sec_end else (rest, "")
        keep_lines = []
        for line in sec.split("\n"):
            mm = re.match(r"^- \[\[(AMV (\d+)|([^\]|]+)(?:\|[^\]]*)?)\]\]:", line)
            if mm:
                ep = "amv_%d" % int(mm.group(2)) if mm.group(2) else mm.group(3)
                if ep in drop: continue
            keep_lines.append(line)
        sec = "\n".join(keep_lines)
        if not re.search(r"^- ", sec, re.M): head_rest = head.rstrip("\n") + "\n\n"; body = head_rest + after.lstrip("\n")
        else: body = head + "## Appearances" + sec + after
    new = fm + body
    if new != t and APPLY:
        open(path, "w", encoding="utf-8").write(new)
    return new != t

changed = sum(apply_page(pid) for pid in sorted(idx))
print("pages rewritten:" if APPLY else "pages that would change:", changed)
if APPLY: print("applied")
