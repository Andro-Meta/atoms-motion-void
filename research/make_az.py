"""Generate the wiki's A-Z index pages from research/entities_index.json (every named thing in the transcripts).
Run after entity_gaps.py:  python research/make_az.py  -> research/wiki2/pages/a-z*.md"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); PAGES = os.path.join(HERE, "wiki2", "pages")
GROUPS = [("a-z-people", "People and animals", ["character"], "Every named character and animal in the shows."),
          ("a-z-places", "Places", ["place"], "Every named place: towns, streets, buildings, rooms, fields, planets."),
          ("a-z-things", "Things, groups and events", ["thing", "organisation", "event"], "Named objects, vehicles, devices, societies, festivals and storms."),
          ("a-z-works", "Books, plays, songs and sayings", ["work", "concept"], "Works mentioned inside the stories, and Sherwin's invented terms and phrases."),
          ("a-z-real-world", "Real people and things mentioned", ["real-person"], "Real figures the shows mention: actors, writers, singers, presidents.")]

def ep_link(ep, titles):
    m = re.match(r"(?:AMV|amv_)0?(\d+)$", ep)
    if m: return "[[AMV %d]]" % int(m.group(1))
    return "[[%s|%s]]" % (ep, titles.get("amv:" + ep[4:], ep))

def entry(e, titles):
    if e.get("page") and not os.path.exists(os.path.join(PAGES, e["page"] + ".md")): e = dict(e, page=None)   # page deleted
    name = "[[%s|%s]]" % (e["page"], e["name"]) if e.get("page") else "**%s**" % e["name"]
    aka = [a for a in e["aka"] if a != e["name"]][:4]
    eps = "; ".join("%s %s" % (ep_link(ep, titles), ", ".join(ts[:2])) if ts else ep_link(ep, titles) for ep, ts in sorted(e["eps"].items()))
    note = re.sub(r"^[^:]+: ", "", e["notes"][0]) if e["notes"] and not e.get("page") else ""   # a page is checked; the note isn't
    note = note.replace("||", "/").replace("[[", "[").replace("]]", "]")
    return "- %s%s. %s%s" % (name, " (also " + ", ".join(aka) + ")" if aka else "", "||%s|| " % note if note else "", eps)

def main():
    data = json.load(open(os.path.join(HERE, "entities_index.json"), encoding="utf-8"))
    titles = {e["id"]: e["title"] for e in json.load(open(os.path.join(HERE, "..", "assets", "episodes.json"), encoding="utf-8"))["episodes"]}
    hub = []
    for pid, title, types, blurb in GROUPS:
        items = sorted((e for e in data if e["type"] in types), key=lambda e: re.sub(r"^(the|a|an) ", "", e["name"].lower()))
        body, letter = [], None
        for e in items:
            L = (re.sub(r"^(the|a|an) ", "", e["name"].lower())[:1] or "#").upper()
            L = L if L.isalpha() else "#"
            if L != letter: body.append("\n## %s\n" % L); letter = L
            body.append(entry(e, titles))
        front = "---\nid: %s\ntype: topic\nname: A–Z: %s\nepisodes: []\nrelated: [a-z]\nsummary: %s\n---\n" % (pid, title, blurb)
        intro = "%s %d entries, built from a read-through of every transcript. Notes are hidden until tapped (they may give things away). Names with a link have their own page.\n" % (blurb, len(items))
        open(os.path.join(PAGES, pid + ".md"), "w", encoding="utf-8").write(front + intro + "\n".join(body) + "\n")
        hub.append("- [[%s|%s]]: %d entries" % (pid, title, len(items)))
    open(os.path.join(PAGES, "a-z.md"), "w", encoding="utf-8").write(
        "---\nid: a-z\ntype: topic\nname: A–Z index\nepisodes: []\nrelated: []\nsummary: Everything named in the shows, in alphabetical order.\n---\n"
        "Every named person, place, thing and reference across all the shows, in five lists.\n\n" + "\n".join(hub) + "\n")
    print("a-z pages:", len(GROUPS), "entries:", sum(1 for e in data if any(e["type"] in g[2] for g in GROUPS)))

if __name__ == "__main__":
    t = {"amv:thebellwetherdispatch1": "The Bellwether Dispatch 1"}
    assert ep_link("AMV09", t) == "[[AMV 9]]" and ep_link("amv_25", t) == "[[AMV 25]]"
    assert ep_link("amv_thebellwetherdispatch1", t) == "[[amv_thebellwetherdispatch1|The Bellwether Dispatch 1]]"
    main()
