"""Step 0 of CHARS_BRIEF: index character mentions across research/fixed/*.txt.
Writes research/chars_index.json and prints stats (run with --stats for stats only).
Lyrics (lines starting with ♪) are skipped. Names: wikilinks.json names pointing at a character page,
plus the page's own name and aka. Whole-word, case-sensitive, longest first."""
import json, os, re, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PAGES = os.path.join(HERE, "wiki2", "pages")
FIXED = os.path.join(HERE, "fixed")
OUT = os.path.join(HERE, "chars_index.json")
TS = re.compile(r"^\[(\d+:\d{2}(?::\d{2})?)\]\s?(.*)$")

def ep_id(stem):
    m = re.match(r"^AMV0*(\d+)$", stem, re.I)
    return "amv_%d" % int(m.group(1)) if m else stem.lower()

def front(path):
    txt = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    fm, body = {}, txt
    if m:
        for line in m.group(1).split("\n"):
            if ":" in line:
                k, v = line.split(":", 1); fm[k.strip()] = v.strip()
        body = txt[m.end():]
    return fm, body

def load_pages():
    pages = {}
    for p in sorted(glob.glob(os.path.join(PAGES, "*.md"))):
        fm, body = front(p)
        pid = os.path.basename(p)[:-3]
        pages[pid] = {"fm": fm, "body": body, "words": len(body.split())}
    return pages

def page_names(pid, fm):
    names = set()
    if fm.get("name"): names.add(fm["name"].strip('"'))
    try:
        names.update(json.loads(fm.get("aka", "[]") or "[]"))
    except Exception:
        pass
    return names

def episodes_of(fm):
    return [e.strip() for e in fm.get("episodes", "[]").strip("[]").split(",") if e.strip()]

ACC = {}

def main(stats_only):
    global ACC
    if os.path.exists(OUT):
        ACC = json.load(open(OUT, encoding='utf-8')).get('accepted', {})
    pages = load_pages()
    chars = [pid for pid, p in pages.items() if p["fm"].get("type") == "character"]
    charset = set(chars)
    wl = json.load(open(os.path.join(ROOT, "assets", "wikilinks.json"), encoding="utf-8"))
    name_to_page = {}   # name -> page id (character pages only)
    for name, target in wl:
        if target in charset and not name.startswith(("Sherwin", "Sleeves")):
            name_to_page.setdefault(name, target)
    for pid in chars:
        for n in page_names(pid, pages[pid]["fm"]):
            if not n.startswith(("Sherwin", "Sleeves")):
                name_to_page.setdefault(n, pid)
    names = sorted((n for n in name_to_page if len(n) >= 3), key=lambda n: -len(n))
    pat = re.compile(r"(?<![\w'])(" + "|".join(re.escape(n) for n in names) + r")(?![\w])")

    files = sorted(glob.glob(os.path.join(FIXED, "*.txt")))
    lines_by_pid = {pid: [] for pid in chars}
    cap_hits = {}      # candidate -> {ep: count}
    cap_lower = {}     # lowercase-occurrence counts
    cap_re = re.compile(r"(?<![.!?\"'“”]\s)(?<!^)\b([A-Z][a-z]{2,}(?: [A-Z][a-z]{2,})?)\b")
    for f in files:
        ep = ep_id(os.path.splitext(os.path.basename(f))[0])
        for raw in open(f, encoding="utf-8").read().split("\n"):
            m = TS.match(raw.strip())
            if not m or m.group(2).startswith("♪"):
                continue
            ts, text = m.group(1), m.group(2)
            seen = set()
            for hit in pat.finditer(text):
                pid = name_to_page[hit.group(1)]
                if pid not in seen:
                    seen.add(pid); lines_by_pid[pid].append([ep, ts, text])
            for w in re.findall(r"\b[A-Za-z]{3,}\b", text):
                if w.islower():
                    cap_lower[w.lower()] = cap_lower.get(w.lower(), 0) + 1
            for c in cap_re.findall(text):
                cap_hits.setdefault(c, {}).setdefault(ep, 0)
                cap_hits[c][ep] += 1
    known = set(name_to_page) | {p for p in pages}
    known_low = {k.lower() for k in known}
    candidates = []
    for c, eps in cap_hits.items():
        if c in name_to_page or c.lower() in known_low: continue
        if any(c.lower() == pid.replace("-", " ") for pid in pages): continue
        if len(eps) < 2: continue
        total = sum(eps.values())
        if cap_lower.get(c.lower(), 0) >= total: continue       # usually a common word
        candidates.append({"name": c, "episodes": len(eps), "mentions": total})
    candidates.sort(key=lambda d: (-d["episodes"], -d["mentions"]))
    candidates = candidates[:300]

    index = {"characters": {pid: {"names": sorted(n for n in name_to_page if name_to_page[n] == pid),
                                  "lines": lines_by_pid[pid]} for pid in chars},
             "candidates": candidates}
    if not stats_only:
        if ACC: index["accepted"] = ACC
        json.dump(index, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    missing = 0
    for pid in chars:
        have = set(episodes_of(pages[pid]["fm"]))
        want = set(ACC.get(pid, [])) if ACC else {ln[0] for ln in lines_by_pid[pid]}
        if want - have: missing += 1
    under = sum(1 for pid in chars if pages[pid]["words"] < 150)
    print("character pages: %d" % len(chars))
    print("pages missing episodes they are mentioned in: %d" % missing)
    print("character pages under 150 words: %d" % under)
    print("unlinked candidates (2+ episodes, no page): %d" % len(candidates))
    print("untagged spoilers (no {AMV n} tag) in character pages: %d" % untagged(chars, pages))
    if not stats_only:
        print("wrote", OUT)

def untagged(chars, pages):
    n = 0
    for pid in chars:
        body = pages[pid]["body"]
        n += sum(1 for m in re.finditer(r"\|\|(.+?)\|\|", body, re.S) if not m.group(1).startswith("{"))
        n += len(re.findall(r"^:::spoiler(?! \{)", body, re.M))
    return n

if __name__ == "__main__":
    main("--stats" in sys.argv)
