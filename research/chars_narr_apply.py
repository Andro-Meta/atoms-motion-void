"""Append narrative sections (hand-written from indexed lines) to character pages. Usage: chars_narr_apply.py batch.json
batch.json = {pageid: markdown}. Adds '## More from the transcripts' with the text, or appends to it if present."""
import json, os, sys
PAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wiki2", "pages")
HEAD = "## More from the transcripts"
for pid, md in json.load(open(sys.argv[1], encoding="utf-8")).items():
    p = os.path.join(PAGES, pid + ".md")
    t = open(p, encoding="utf-8").read().rstrip("\n") + "\n"
    t = t + ("\n" if HEAD in t else "\n" + HEAD + "\n") + md.strip() + "\n"
    open(p, "w", encoding="utf-8").write(t)
    print("ok", pid)
