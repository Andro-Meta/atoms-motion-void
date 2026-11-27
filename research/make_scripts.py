"""Turn whisper transcripts (research/transcripts) into the app's scripts (assets/scripts/<id>.txt).

Each script line is "<seconds>\t<paragraph>". Paragraphs break at pauses (estimated from start times and speaking
rate) or once long enough at a sentence end. Repeated lines (song choruses, whisper loops) and music markers go.
Run from amv-app:  python research/make_scripts.py      Self-check:  python research/make_scripts.py --test
"""
import json, os, re, sys
import names   # correct spellings of the show's names (research/names.json)

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, DST = os.path.join(HERE, "transcripts"), os.path.join(HERE, "..", "assets", "scripts")
FIXES = [  # whisper's usual mishearings of names in the show
    (r"\bAdams?,? [Mm]otion,? (and|&) [Tt]he [Vv]oid\b", "Atoms, Motion & the Void"),
    (r"\bAtoms,? [Mm]otion,? (and|&) [Tt]he [Vv]oid\b", "Atoms, Motion & the Void"),
    (r"\bSherwin Sleeve\b", "Sherwin Sleeves"),
    (r"\bSherman Sleeves\b", "Sherwin Sleeves"),
    (r"\bMarket Mountain\b", "Marked Mountain"),
]
WPS = 2.6  # words per second, Sherwin's pace


def parse(text):
    lines = []
    for m in re.finditer(r"^\[(\d+):(\d+)\] (.*)$", text, re.M):
        lines.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3).strip()))
    return lines


def clean(lines):
    out, seen = [], []
    for t, s in lines:
        for a, b in FIXES: s = re.sub(a, b, s)
        s = names.fix(s)
        bare = re.sub(r"[^a-z]", "", s.lower())
        if not bare or set(s) <= set("♪ .-"): continue
        if bare in seen[-3:]: continue  # chorus / whisper repeating itself
        seen.append(bare)
        out.append((t, s))
    return out


def paragraphs(lines, max_words=90, quote_hold=1e9):
    paras, cur, start = [], [], 0
    song = lambda x: x.startswith("♪")
    for i, (t, s) in enumerate(lines):
        if not cur: start = t
        cur.append(s)
        words = sum(len(x.split()) for x in cur)
        nxt = lines[i + 1][0] if i + 1 < len(lines) else None
        if nxt is not None and song(s) != song(lines[i + 1][1]):   # lyrics never share a paragraph with narration
            paras.append((start, (" / " if song(s) else " ").join(cur))); cur = []; continue
        if song(s):   # a run of lyric lines is one paragraph: "♪ line / line / line"
            if nxt is None: paras.append((start, " / ".join(x.lstrip("♪ ") if j else x for j, x in enumerate(cur))))
            continue
        gap = 0 if nxt is None else nxt - t - len(s.split()) / WPS   # silence after this line, roughly
        bare = s.rstrip("\"'”’")
        open_ = nxt is not None and (bare[-1:] in ",;:-" or lines[i + 1][1][:1].islower())   # sentence runs on ("…," she said)
        open_ = open_ or " ".join(cur).count('"') % 2 == 1 and t - start < quote_hold   # inside a quotation: keep the speech in one paragraph
        end = bare[-1:] in ".!?—…" and not open_
        if nxt is None or gap > 20 or gap > 5 and not open_ or end and (words >= max_words or gap > 1.5 and words >= 35):
            paras.append((start, " ".join(cur)))   # a pause mid-sentence is Sherwin breathing, not a new paragraph
            cur = []
        elif words >= 2 * max_words:   # long run: break after its last full stop
            text = " ".join(cur)
            k = max(text.rfind(". ", 0, len(text) - 40), text.rfind("? ", 0, len(text) - 40), text.rfind("! ", 0, len(text) - 40))
            if k > len(text) // 3:
                rest = text[k + 2:]
                if text[:k].count('"') % 2 and not rest.startswith('"'): rest = '"' + rest   # a long speech: the quote reopens, as in a book
                paras.append((start, text[:k + 1])); cur = [rest]; start = t
    readable = lambda p: re.sub(r"\s*\[unclear\]\s*", " … ", p).replace(" … .", "….").replace(" … ,", "…,").strip()   # the app shows a gap, not a code
    return [(t, readable(names.fix(re.sub(r" / ♪ ", " / ", p)))) for t, p in paras]   # again: names split across two lines


def turns(paras):
    """A new paragraph for each speaker, as in a book: split where one quotation ends and the next begins with no
    narration between ('…?" "…'). The new paragraph's time is interpolated by word position."""
    V = r"(?:said|asked|replied|cried|called|whispered|prompted|shouted|answered|added|continued|says|asks)"
    who_re = re.compile(r'"\s*(?:,\s*)?(?:(I|he|she|[A-Z][a-z]+(?: [A-Z][a-z]+)?) ' + V + r'|' + V + r' (he|she|[A-Z][a-z]+(?: [A-Z][a-z]+)?))')
    def who(seg):   # the speaker a segment's own attribution names ("…," she said), or None
        m = who_re.search(seg)
        return (m.group(1) or m.group(2)) if m else None
    def by_speaker(p):   # also split where a narration sentence ends and a quotation by a different named speaker starts
        segs, groups = re.split(r'(?<=[.?!…])\s+(?=")', p), []
        for s in segs:
            w = who(s)
            if groups and not (w and groups[-1][1] and w != groups[-1][1]):
                groups[-1] = (groups[-1][0] + " " + s, groups[-1][1] or w)
            else: groups.append((s, w))
        return [g for g, _ in groups]
    out = []
    for i, (t, p) in enumerate(paras):
        parts = [y for x in re.split(r'(?<=[.?!,—…]")\s+(?=")', p) for y in by_speaker(x)]
        if len(parts) == 1 or p.startswith("♪"): out.append((t, p)); continue
        total = len(p.split()); t2 = paras[i + 1][0] if i + 1 < len(paras) else t + total / WPS
        done = 0
        for x in parts:
            out.append((int(t + (t2 - t) * done / total), x)); done += len(x.split())
    return out


def name_for(fname):
    m = re.match(r"AMV(\d+)\.txt$", fname)  # the first batch was named AMV09.txt
    return "amv_%d" % int(m.group(1)) if m else fname[:-4]


def main():
    os.makedirs(DST, exist_ok=True)
    n = 0
    fixed = os.path.join(HERE, "fixed")   # proofread copies (PROOF_BRIEF.md) win over raw whisper output
    for f in sorted(os.listdir(SRC)):
        if not f.endswith(".txt"): continue
        src = os.path.join(fixed, f) if os.path.exists(os.path.join(fixed, f)) else os.path.join(SRC, f)
        keep, names.RULES = names.RULES, (names.rules_for(f) if names.rules_for(f) is not None else names.RULES)
        hold = 45 if names.rules_for(f) == [] else 1e9   # unproofread whisper (Unputdownable) leaves quotes open for minutes: don't hold a "speech" past 45 s
        lines = clean(parse(open(src, encoding="utf-8").read()))
        paras = turns(paragraphs(lines, quote_hold=hold))
        names.RULES = keep
        with open(os.path.join(DST, name_for(f) + ".txt"), "w", encoding="utf-8", newline="\n") as o:
            for t, p in paras: o.write("%d\t%s\n" % (t, p))
        # the read-along card's anchors: each transcript line's second and first three words, so the highlight is placed
        # between them instead of spread evenly over a paragraph (measured: typical lag 0.9 s -> 0.4 s, worst tenth 8.6 s -> 2.6 s)
        with open(os.path.join(DST, name_for(f) + ".times"), "w", encoding="utf-8", newline="\n") as o:
            for t, ln in lines:
                w = [x for x in (re.sub(r"[^a-z0-9]", "", y.lower()) for y in ln.split()) if x][:3]
                if len(w) == 3 and not ln.startswith("♪"): o.write("%d\t%s\n" % (t, " ".join(w)))
        n += 1
    print("%d scripts -> %s" % (n, os.path.normpath(DST)))
    import names_check   # the master transcripts should already use every right spelling, not rely on fixing at build time
    texts = {f[:-4]: open(os.path.join(fixed, f), encoding="utf-8").read() for f in os.listdir(fixed) if f.endswith(".txt") and names.rules_for(f) is None}
    left = names_check.listed_left(texts)
    print("names: %s" % ("all spelled right" if not left else "%d known misspellings left in research/fixed (run names_check.py --apply)" % len(left)))


def test():
    long = " ".join(["word"] * 40) + "."
    raw = "x\n\n[00:00] The Stalwarts\n[00:04] The Stalwarts\n[00:56] You're listening to Adams, Motion and The Void\n" \
          "[01:09] I went through a bit of a dark patch,\n[01:12] " + long + "\n[01:30] Later, a new thought.\n"
    p = paragraphs(clean(parse(raw)))
    assert p[0] == (0, "The Stalwarts"), p            # chorus repeat dropped
    assert "Atoms, Motion & the Void" in p[1][1], p     # name fixed; the 52 s gap made a new paragraph
    assert p[2][1].startswith("I went through") and p[2][1].endswith("word."), p   # no break mid-sentence (the comma)
    assert p[-1] == (90, "Later, a new thought."), p   # a pause after a sentence breaks the paragraph
    p = paragraphs(clean(parse("x\n\n[00:00] He said, and then\n[00:09] he stopped.\n[00:40] Next.\n")))
    assert p[0] == (0, "He said, and then he stopped."), p   # a pause mid-sentence doesn't split it
    p = paragraphs(clean(parse("x\n\n[00:00] " + long + "\n[00:20] \"Wait.\n[00:30] Please,\"\n[00:40] she said. Then quiet.\n[01:30] Next.\n")))
    assert p[1] == (20, "\"Wait. Please,\" she said. Then quiet."), p   # a quotation and its "she said" stay together
    p = paragraphs([(0, '"' + "Word " * 120 + "end.")] + [(i * 4 + 4, "Word " * 9 + "end. More") for i in range(30)] + [(130, 'Fin."')])
    assert len(p) > 2 and all(x.startswith('"') for _, x in p), p   # a long speech splits, each part opening with a quote
    p = paragraphs([(i * 4, "Word " * 9 + "end. More") for i in range(30)] + [(130, "Fin.")])
    assert all(len(x.split()) <= 200 for _, x in p) and len(p) > 2, p   # long runs get broken at a full stop
    p = turns([(0, '"Skate?" I said. "Yes." "Why?" she asked.'), (10, "Next.")])
    assert p == [(0, '"Skate?" I said. "Yes."'), (5, '"Why?" she asked.'), (10, "Next.")], p   # new speaker, new paragraph
    p = turns([(0, 'She sat. "One thing," she said. "Yes?" I said. "Whales," she said. "Oh." I sat.'), (20, "Next.")])
    assert [x for _, x in p] == ['She sat. "One thing," she said.', '"Yes?" I said.', '"Whales," she said. "Oh." I sat.', "Next."], p   # an unattributed quote stays with the one before
    assert name_for("AMV09.txt") == "amv_9" and name_for("amv_thebellwetherdispatch1.txt") == "amv_thebellwetherdispatch1"
    print("ok")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
