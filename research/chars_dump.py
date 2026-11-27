"""Print a character page and its accepted index lines. Usage: chars_dump.py id [id ...]"""
import json, sys
data = json.load(open("chars_index.json", encoding="utf-8"))
d, acc = data["characters"], data.get("accepted", {})
for pid in sys.argv[1:]:
    print("=" * 10, pid)
    print(open("wiki2/pages/%s.md" % pid, encoding="utf-8").read())
    lines = [l for l in d[pid]["lines"] if l[0] in acc.get(pid, [l[0]])]
    print("-- index (%d lines):" % len(lines))
    for ep, ts, text in lines:
        print("%s %s %s" % (ep, ts, text))
