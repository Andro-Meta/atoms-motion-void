"""Export every gap ([unclear]) and every open spelling question in the scripts for the app's "Fill the gaps" tool.
-> assets/fixes.json. Each item says where it is (episode, the line's time, the script paragraph's time and which
"…" in that paragraph), the words around it, and what four independent transcriptions heard there.
Run from amv-app after make_scripts.py:  python research/make_fixes.py      Self-check: --test"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_scripts as M
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, "..")
VOTES = os.path.join(os.environ.get("AMV_VOTES", r"C:\Users\Owner\AppData\Local\Temp\claude\7f03b630f220a78e\514a0697-03d0-409b-810f-e42cfcd58cc6\scratchpad\vote"), "unclear_out.json")
WORDS = []   # Petipan and orchards: both confirmed by ear in the app (Nov 2026)
TOK = "ZZGAP%dZZ"

def echoes(sug, after):
    """A suggestion that only repeats the words right after the gap (the aligner overshot) is no help."""
    w, a = re.findall(r"[a-z0-9']+", sug.lower()), re.findall(r"[a-z0-9']+", after.lower())[:12]
    i = 0
    for x in a:
        if i < len(w) and x == w[i]: i += 1
    return len(w) > 0 and i == len(w)

def context_before(text, least=30, most=70):
    """The last `least`+ words of text, starting at a sentence start if one is within `most` words."""
    w = text.split(" ")
    if len(w) <= least: return text
    for i in range(len(w) - least, max(0, len(w) - most) - 1, -1):
        if i > 0 and re.search(r"([.!?…][\"”’]?|\n)$", w[i - 1]): return " ".join(w[i:])
    return "…" + " ".join(w[-least:])

def context_after(text, least=30, most=70):
    """The first `least`+ words of text, ending at a sentence end if one is within `most` words."""
    w = text.split(" ")
    if len(w) <= least: return text
    for i in range(least, min(len(w), most) + 1):
        if re.search(r"[.!?…][\"”’]?$", w[i - 1]): return " ".join(w[:i])
    return " ".join(w[:least]) + "…"

SENT_END = re.compile(r"[.!?…][\"”’']?(?=\s|$)|\n\n")

def passage(ctx_b, ctx_a):
    """Whole sentences around the gap for the "fix the whole sentence" box: the sentence before, the gap's own
    sentence and the sentence after. Returns (part before the gap, part after), never cut mid-word."""
    ends = [m.end() for m in SENT_END.finditer(ctx_b)]
    ends = [e for e in ends if e < len(ctx_b.rstrip())]
    ends = [e for k, e in enumerate(ends) if k + 1 == len(ends) or ends[k + 1] - e > 3]   # "." then a paragraph break is one boundary
    start = ends[-2] if len(ends) >= 2 else (0 if not ctx_b.startswith("…") else (ends[0] if ends else 0))
    pb = ctx_b[start:].strip()
    found = [m.end() for m in SENT_END.finditer(ctx_a)]
    found = [e for k, e in enumerate(found) if k == 0 or e - found[k - 1] > 3]
    pa = ctx_a[:found[1]] if len(found) >= 2 else ctx_a.rstrip("…")
    return pb.replace("\n\n", " "), pa.strip().replace("\n\n", " ")

def trim(sug, after):
    """Cut a suggestion where it runs on into the words that follow the gap ("shimes. The nearest customer…" -> "shimes")."""
    sw, aw = sug.split(), re.findall(r"[a-z0-9']+", after.lower())[:3]
    toks = [re.sub(r"[^a-z0-9']", "", x.lower()) for x in sw]
    for i in range(1, len(sw)):
        if aw[:2] and toks[i:i + 2] == aw[:2]: sw = sw[:i]; break
    return " ".join(sw).strip(" .,;:")

def ep_id(name): return "amv:" + M.name_for(name + ".txt")[4:]

REFILL = os.path.join(os.path.dirname(VOTES), "refill_out.json")   # hearings at the audio-located spot (vote.py fixes)

def gaps(name, text, heard):
    """One item per [unclear] in this transcript, located in the script paragraphs the app shows."""
    lines, n, out = text.split("\n"), 0, []
    stamp = {}
    for i, l in enumerate(lines):
        m = re.match(r"^\[(\d+):(\d\d)\]", l)
        while "[unclear]" in lines[i]:
            k = lines[i][:lines[i].index("[unclear]")].count(TOK[:4])   # gaps already tokenised on this line
            stamp[n] = (int(m.group(1)) * 60 + int(m.group(2)), "%s:%s" % (m.group(1), m.group(2)), sum(1 for j in range(n) if stamp[j][1] == "%s:%s" % (m.group(1), m.group(2))))
            lines[i] = lines[i].replace("[unclear]", TOK % n, 1); n += 1
    paras = M.turns(M.paragraphs(M.clean(M.parse("\n".join(lines)))))
    flat = lambda x: re.sub(r"ZZGAP\d+ZZ", "…", x)
    for pi, (pt, p) in enumerate(paras):
        if p.startswith("♪"): continue   # a gap in a song's lyrics: not what the tool is for
        for m in re.finditer(r"ZZGAP(\d+)ZZ", p):
            g = int(m.group(1)); t, mmss, k = stamp[g]
            before = re.sub(r"ZZGAP\d+ZZ", "…", p[:m.start()]).rstrip()   # as the app shows it: the gap hugs the word before
            after = re.sub(r"ZZGAP\d+ZZ", "…", p[m.end():]).lstrip()
            # what the reader sees: enough words either side, across paragraph breaks, whole sentences where possible
            prev = "\n\n".join(flat(x) for _, x in paras[max(0, pi - 3):pi] if not x.startswith("♪"))
            nxt = "\n\n".join(flat(x) for _, x in paras[pi + 1:pi + 4] if not x.startswith("♪"))
            ctx_b = context_before((prev + "\n\n" if prev else "") + before)
            ctx_a = context_after(after + ("\n\n" + nxt if nxt else ""))
            sug = []
            for h in heard.get("%s@%d#%d" % (ep_id(name), t, k), []) + heard.get((name, mmss, k), []):
                h = trim(h or "", ctx_a)
                if h and len(h.split()) <= 6 and h.lower() not in [s.lower() for s in sug] and not echoes(h, ctx_a): sug.append(h)
            out.append({"key": "%s@%d#%d" % (ep_id(name), t, k), "ep": ep_id(name), "line": t, "para": pt,
                        "k": p[:m.start()].count("ZZGAP"), "before": before[-220:], "after": after[:160], "anchor": before[-30:], "ctxBefore": ctx_b, "ctxAfter": ctx_a, "pb": passage(ctx_b, ctx_a)[0], "pa": passage(ctx_b, ctx_a)[1],
                        "heard": sug})
    return out

def words(name, text):
    out = []
    for n, w, every, note in WORDS:
        if n != name: continue
        paras = M.turns(M.paragraphs(M.clean(M.parse(text))))
        for pt, p in paras:
            i = p.find(w)
            if i < 0: continue
            out.append({"key": "%s@word:%s" % (ep_id(name), w), "ep": ep_id(name), "line": pt, "para": pt, "k": -1, "word": w,
                        "all": every, "before": p[max(0, i - 220):i], "anchor": p[max(0, i - 30):i], "after": p[i + len(w):i + len(w) + 160], "heard": [], "note": note})
            break
    return out

def main():
    heard = {}
    if os.path.exists(VOTES):
        for r in json.load(open(VOTES, encoding="utf-8")):
            heard[(r["file"], r["time"], r["k"])] = [v for v in r["fills"].values()]
    if os.path.exists(REFILL):   # better: heard where the gap really is in the audio
        for r in json.load(open(REFILL, encoding="utf-8")): heard[r["key"]] = [v for v in r["fills"].values()]
    ctx = os.path.join(HERE, "context_suggestions.json")   # guesses from context (no hearing backs them): offered first
    if os.path.exists(ctx):
        for k, v in json.load(open(ctx, encoding="utf-8")).items(): heard[k] = v + heard.get(k, [])
    items = []
    for f in sorted(os.listdir(os.path.join(HERE, "fixed"))):
        if not f.endswith(".txt"): continue
        text = open(os.path.join(HERE, "fixed", f), encoding="utf-8").read()
        items += words(f[:-4], text) + gaps(f[:-4], text, heard)
    sent = os.path.join(os.path.dirname(VOTES), "sentences.json")   # each gap heard as one continuous passage
    if os.path.exists(sent):
        S = json.load(open(sent, encoding="utf-8"))
        for i in items:
            if i["key"] in S and S[i["key"]]["sentence"]: i["heardAs"] = S[i["key"]]["sentence"]
    old = os.path.join(APP, "assets", "fixes.json")
    if os.path.exists(old):   # keep the audio positions locate_gaps.py found
        at = {i["key"]: i["at"] for i in json.load(open(old, encoding="utf-8"))["items"] if "at" in i}
        for i in items:
            if i["key"] in at: i["at"] = at[i["key"]]
    json.dump({"items": items}, open(old, "w", encoding="utf-8"), ensure_ascii=False)
    print("%d items (%d with suggestions)" % (len(items), sum(1 for i in items if i["heard"])))

def test():
    t = "T\nB\n\n[00:00] He said the [unclear] was red.\n[00:04] And the [unclear] and [unclear] too.\n"
    g = gaps("amv_3", t, {("amv_3", "00:04", 1): ["cat", "Cat.", None, "cat"]})
    assert [x["k"] for x in g] == [0, 1, 2] and g[2]["heard"] == ["cat"], g
    assert passage("All black." + chr(10) * 2 + "I", "and strolled. Next one. More.") == ("All black. I", "and strolled. Next one.")
    pb, pa = passage("One. Two words here. Three and", ", four. Five six. Seven.")
    assert (pb, pa) == ("Two words here. Three and", ", four. Five six."), (pb, pa)
    assert trim("shimes. The nearest customer, whose name", ". The nearest customer, whose name I learned") == "shimes"
    assert context_after("a b. c d e", least=2, most=5) == "a b." and context_before("x y. z w", least=2, most=4) == "z w"
    assert echoes("myopic, and have glare", ", and I am myopic, and have glare sensitivity") and not echoes("blind", ", and I am myopic")
    assert g[0]["ep"] == "amv:3" and g[0]["before"].endswith("said the") and g[1]["line"] == 4, g
    print("ok")

if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
