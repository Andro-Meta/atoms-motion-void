"""Steps 1-2 of CHARS_BRIEF, mechanical part. Usage: chars_enrich.py [--apply]
- front matter: episodes/first updated from chars_index.json (every episode the name appears in)
- spoilers (||..|| and :::spoiler blocks) get an episode tag: {AMV n} or {episode-file-id}
  tag source: first explicit citation inside the spoiler, else a transcript timestamp that matches one index line.
- episodes the body never cites get an '## Appearances' list (episode + minutes), taken from the index.
Prints unsure spoilers for hand review."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "wiki2", "pages")
APPLY = "--apply" in sys.argv
_data = json.load(open(os.path.join(HERE, "chars_index.json"), encoding="utf-8"))
idx = _data["characters"]
ACCEPTED = _data.get("accepted", {})
eptitle = {}
for e in json.load(open(os.path.join(HERE, "..", "assets", "episodes.json"), encoding="utf-8"))["episodes"]:
    eptitle["amv_" + e["id"][4:]] = (e["n"], e["title"])

def ekey(ep):
    m = re.match(r"amv_(\d+)$", ep)
    return (0, int(m.group(1)), "") if m else (1, 0, ep)

def label(ep):
    m = re.match(r"amv_(\d+)$", ep)
    return "AMV %d" % int(m.group(1)) if m else ep

def link(ep):
    m = re.match(r"amv_(\d+)$", ep)
    if m: return "[[AMV %d]]" % int(m.group(1))
    return "[[%s|%s]]" % (ep, eptitle.get(ep, (None, ep))[1])

SPECIAL_REFS = [(r"\bOFS 1[–-]4\b", "amv_onefellswoopchapters1through4"), (r"\bOFS 5[–-]8\b", "amv_onefellswoopchapters58"),
                (r"\bStarlight Express\b", "amv_thestarlightexpress")]

def explicit(text):
    hits = []
    for m in re.finditer(r"\[\[AMV (\d+)(?:\]\]|\|)|\bAMV (\d+)\b|\[\[(amv_[A-Za-z0-9_]+)|\bDispatch (\d)\b", text):
        if m.group(1) or m.group(2): hits.append((m.start(), "amv_%d" % int(m.group(1) or m.group(2))))
        elif m.group(3): hits.append((m.start(), m.group(3)))
        else: hits.append((m.start(), "amv_thebellwetherdispatch%s" % m.group(4)))
    for pat, ep in SPECIAL_REFS:
        m = re.search(pat, text)
        if m: hits.append((m.start(), ep))
    return [ep for _, ep in sorted(hits)]

import glob
FULLTS = {}
for f in glob.glob(os.path.join(HERE, "fixed", "*.txt")):
    stem = os.path.splitext(os.path.basename(f))[0]
    m = re.match(r"^AMV0*(\d+)$", stem, re.I)
    ep = "amv_%d" % int(m.group(1)) if m else stem.lower()
    for raw in open(f, encoding="utf-8").read().split(chr(10)):
        mm = re.match(r"^\[(\d+:\d{2})\]", raw.strip())
        if mm: FULLTS.setdefault(mm.group(1), set()).add(ep)

def tag_for(text, tsmap, page_eps, tail=''):
    ex = explicit(text) or explicit(tail)
    if ex: return ex[0], "cite"
    for ts in re.findall(r"(\d{1,3}:\d{2})", text):
        eps = sorted(set(tsmap.get(ts, [])) | (FULLTS.get(ts, set()) & set(page_eps)), key=ekey)
        if eps: return eps[0], "time"
    if page_eps: return page_eps[-1], "latest"   # no citation or timestamp: hide until the last episode that names them
    return None, None

PAGE_EPS = {}
LATEST = []
UNSURE, STATS = [], {"inline": 0, "block": 0, "pages": 0, "appear": 0}

def tag_spoilers(pid, body, tsmap):
    body = re.sub(r"\|\|\{[^}]*\} ", "||", body)
    body = re.sub(r"^:::spoiler \{[^}]*\} ?", ":::spoiler ", body, flags=re.M)
    def tag_text(t, where, tail=''):
        ep, how = tag_for(t, tsmap, PAGE_EPS[pid], tail)
        if ep is None:
            UNSURE.append((pid, where, t[:90].replace("\n", " "))); return None
        if how == "latest":
            LATEST.append((pid, t[:70].replace(chr(10), " "), re.findall(r"\d{1,3}:\d{2}", t)))
        return label(ep) if how else None
    # blocks first
    parts = re.split(r"(^:::spoiler[^\n]*\n.*?\n:::[ \t]*$)", body, flags=re.M | re.S)
    out = []
    for i, part in enumerate(parts):
        if part.startswith(":::spoiler"):
            m = re.match(r"^:::spoiler(?P<title>[^\n]*)\n(?P<body>.*?)\n:::[ \t]*$", part, re.S)
            title = m.group("title").strip()
            if not title.startswith("{"):
                lab = tag_text(m.group("body"), "block:" + title[:40])
                if lab:
                    STATS["block"] += 1
                    title = "{%s} %s" % (lab, title) if title else "{%s}" % lab
                    part = ":::spoiler %s\n%s\n:::" % (title, m.group("body"))
                else:
                    part = ":::spoiler %s\n%s\n:::" % (title, m.group("body")) if title else part
            out.append(part)
        else:
            def inline(m):
                t = m.group(1)
                if t.startswith("{"): return m.group(0)
                lab = tag_text(t, "inline:" + t[:40], m.string[m.end():].split(chr(10))[0])
                if not lab: return m.group(0)
                STATS["inline"] += 1
                return "||{%s} %s||" % (lab, t)
            out.append(re.sub(r"\|\|(.+?)\|\|", inline, part, flags=re.S))
    return "".join(out)

def add_appearances(pid, body, eps, tsmap):
    missing = []
    for ep in eps:
        m = re.match(r"amv_(\d+)$", ep)
        covered = re.search(r"(?<![\w])" + re.escape(ep) + r"(?!\w)", body) or (m and ("AMV %d]]" % int(m.group(1)) in body or "AMV %d|" % int(m.group(1)) in body))
        if not covered: missing.append(ep)
    if not missing: return body
    lines = []
    for ep in missing:
        ts = []
        for e2, t, _ in idx[pid]["lines"]:
            if e2 == ep and t not in ts: ts.append(t)
        n = sum(1 for e2, _, _ in idx[pid]["lines"] if e2 == ep)
        lines.append("- %s: %s%s" % (link(ep), ", ".join(ts[:10]), " (+%d more)" % (len(ts) - 10) if len(ts) > 10 else ""))
        STATS["appear"] += 1
    if "\n## Appearances\n" in body:
        return body.replace("\n## Appearances\n", "\n## Appearances\n" + "\n".join(lines) + "\n", 1)
    return body.rstrip("\n") + "\n\n## Appearances\n" + "\n".join(lines) + "\n"

def process(pid):
    path = os.path.join(PAGES, pid + ".md")
    txt = open(path, encoding="utf-8").read()
    m = re.match(r"^(---\n.*?\n---\n)(.*)$", txt, re.S)
    fm, body = m.group(1), m.group(2)
    lines = [l for l in idx[pid]["lines"] if (pid not in ACCEPTED or l[0] in ACCEPTED[pid])]
    eps = sorted({e for e, _, _ in lines}, key=ekey)
    PAGE_EPS[pid] = eps
    PAGE_EPS[pid] = eps
    tsmap = {}
    for e, t, _ in lines: tsmap.setdefault(t, set()).add(e)
    fmlines = fm.split("\n")
    old_eps = re.search(r"^episodes: \[(.*)\]$", fm, re.M)
    have = [x.strip() for x in old_eps.group(1).split(",") if x.strip()] if old_eps else []
    allep = sorted(set(have) | set(eps), key=ekey)
    PAGE_EPS[pid] = allep
    if allep:
        fm = re.sub(r"^episodes: \[.*\]$", "episodes: [%s]" % ", ".join(allep), fm, count=1, flags=re.M)
        if re.search(r"^first: .*$", fm, re.M):
            fm = re.sub(r"^first: .*$", "first: %s" % allep[0], fm, count=1, flags=re.M)
    body = tag_spoilers(pid, body, tsmap)
    body = add_appearances(pid, body, eps, tsmap)
    new = fm + body
    if new != txt:
        STATS["pages"] += 1
        if APPLY: open(path, "w", encoding="utf-8").write(new)

for pid in sorted(idx):
    process(pid)
print("pages changed:", STATS["pages"], "| inline spoilers tagged:", STATS["inline"], "| block spoilers tagged:", STATS["block"], "| appearance bullets added:", STATS["appear"])
print("latest-episode fallbacks:", len(LATEST))
print("unsure spoilers:", len(UNSURE))
for u in UNSURE[:60]: print("  ", u)
print("APPLIED" if APPLY else "dry run (no files written)")

# --all-spoilers: tag spoilers on every other page (no index; episodes from front matter, timestamps from full transcripts)
if "--all-spoilers" in sys.argv:
    charset = set(idx)
    n_pages = 0
    for fn in sorted(os.listdir(PAGES)):
        pid = fn[:-3]
        if not fn.endswith(".md") or pid in charset: continue
        path = os.path.join(PAGES, fn)
        txt = open(path, encoding="utf-8").read()
        m = re.match(r"^(---\n.*?\n---\n)(.*)$", txt, re.S)
        if not m or "||" not in m.group(2) and ":::spoiler" not in m.group(2): continue
        fm, body = m.group(1), m.group(2)
        ep_m = re.search(r"^episodes: \[(.*)\]$", fm, re.M)
        page_eps = sorted({x.strip() for x in ep_m.group(1).split(",") if x.strip()}, key=ekey) if ep_m else []
        if not page_eps: page_eps = sorted(set(explicit(body)), key=ekey)
        PAGE_EPS[pid] = page_eps
        new_body = tag_spoilers(pid, body, {})
        if new_body != body:
            n_pages += 1
            if APPLY: open(path, "w", encoding="utf-8").write(fm + new_body)
    print("other pages with spoilers re-tagged:", n_pages, "| unsure now:", len(UNSURE))
    for u in UNSURE[-20:]: print("  ", u)
json.dump(LATEST, open(os.path.join(HERE, "chars_latest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
