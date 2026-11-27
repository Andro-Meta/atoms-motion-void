"""Correct spellings for the show's names (research/names.json), shared by make_scripts.py and wiki.py.
fix(text) replaces whisper's mis-hearings with the canonical spelling; strip_notes(text) also drops the
research notes about those mis-hearings ("(whisper: ...)") so readers only ever see the right names.
Self-check:  python research/names.py"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))


def _load():
    try:
        d = json.load(open(os.path.join(HERE, "names.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rules = []
    for n in d.get("names", []):
        for v in n.get("variants", []):
            case = isinstance(v, dict) and v.get("case_sensitive")
            v = v.get("variant") or v.get("text") if isinstance(v, dict) else v
            if not v or v == n["canonical"]: continue
            pat = re.escape(v).replace(r"\ ", r"[\s-]+")
            if n.get("words", True): pat = r"(?<![\w'])" + pat + r"(?!\w)"   # "Montmany's" still matches
            rules.append((len(v), re.compile(pat, 0 if case else re.I), n["canonical"]))
    rules.sort(key=lambda r: -r[0])   # longest first, so "Show in Sleeves" wins over a shorter variant inside it
    return [(p, c) for _, p, c in rules]


RULES = _load()
OUTSIDE = ("unputdownable",)   # Sean's own serials outside AMV: their names are their own (Arthur Jenkins is not Artur Barrel-Bain)


def rules_for(key):
    """[] (no fixes) for a show or page outside the AMV story, else None (the normal rules)."""
    return [] if any(o in (key or "").lower() for o in OUTSIDE) else None


def fix(text, rules=None):
    for pat, canon in (RULES if rules is None else rules):
        text = pat.sub(canon, text)
    return text


NOTE = re.compile(r"\s*\((?:[^()]*?\b(?:whisper|transcri\w*|heard as|spelling variants?|variants?)\b[^()]*)\)", re.I)


def strip_notes(text, rules=None):
    """For reader-facing pages: drop '(whisper: "Shewan", ...)' style notes, then fix what's left."""
    return fix(NOTE.sub("", text), rules)


if __name__ == "__main__":
    test_rules = [(re.compile(r"(?<![\w'])Show[\s-]+in[\s-]+Sleeves(?![\w'])", re.I), "Sherwin Sleeves"),
                  (re.compile(r"(?<![\w'])Market[\s-]+Mountain(?![\w'])", re.I), "Marked Mountain")]
    assert fix("I'm Show in Sleeves on Market Mountain.", test_rules) == "I'm Sherwin Sleeves on Marked Mountain."
    assert fix("the supermarket mountain", test_rules) == "the supermarket mountain"    # whole words only
    assert strip_notes('**Sherwin Sleeves** (whisper: "Show in Sleeves", "Shewan") | all', test_rules) == "**Sherwin Sleeves** | all"
    assert strip_notes("Branson (4, 6, 12)", test_rules) == "Branson (4, 6, 12)"     # ordinary brackets stay
    print("ok, %d rules loaded from names.json" % len(RULES))
