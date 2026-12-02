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
    paras, cur, start, at = [], [], 0, []   # at: each line in cur's start time
    song = lambda x: x.startswith("♪")
    for i, (t, s) in enumerate(lines):
        if not cur: start = t
        cur.append(s); at.append(t)
        words = sum(len(x.split()) for x in cur)
        nxt = lines[i + 1][0] if i + 1 < len(lines) else None
        if nxt is not None and song(s) != song(lines[i + 1][1]):   # lyrics never share a paragraph with narration
            paras.append((start, (" / " if song(s) else " ").join(cur))); cur = []; at = []; continue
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
            cur = []; at = []
        elif words >= 2 * max_words:   # long run: break after its last full stop
            text = " ".join(cur)
            k = max(text.rfind(". ", 0, len(text) - 40), text.rfind("? ", 0, len(text) - 40), text.rfind("! ", 0, len(text) - 40))
            if k > len(text) // 3:
                rest = text[k + 2:]
                if text[:k].count('"') % 2 and not rest.startswith('"'): rest = '"' + rest   # a long speech: the quote reopens, as in a book
                # the rest starts inside one of cur's lines: its time is that line's, plus how far into the line (by length)
                j, off = 0, 0
                while j + 1 < len(cur) and off + len(cur[j]) + 1 <= k + 2: off += len(cur[j]) + 1; j += 1
                nt = at[j + 1] if j + 1 < len(at) else nxt if nxt is not None else t
                start2 = int(at[j] + (nt - at[j]) * min(1, (k + 2 - off) / max(1, len(cur[j]))))
                paras.append((start, text[:k + 1])); cur = [rest]; at = [start2]; start = start2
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


def word_times(lines):
    """every transcript word with its time: its line's start, then Sherwin's pace (never past the next line)"""
    out = []
    for j, (t, s) in enumerate(lines):
        ws = [x for x in (re.sub(r"[^a-z0-9]", "", y.lower()) for y in s.split()) if x]
        t1 = min(lines[j + 1][0], t + len(ws) / WPS) if j + 1 < len(lines) else t + len(ws) / WPS
        out += [(t + (t1 - t) * q / max(1, len(ws)), w) for q, w in enumerate(ws)]
    return out


def retime(lines, paras):
    """Each paragraph starts when its own first five words are said, found in the transcript near its estimated time
    (the speaker-turn split guesses by word count, and is up to 50 s out where a pause falls inside)."""
    st = word_times(lines); ws = [w for _, w in st]
    at = {}
    for i in range(len(ws) - 4): at.setdefault(tuple(ws[i:i + 5]), []).append(st[i][0])
    out, last = [], -1
    for t, p in paras:
        key = tuple(x for x in (re.sub(r"[^a-z0-9]", "", y.lower()) for y in p.split()) if x)[:5]
        found = at.get(key, []) if len(key) == 5 else [st[i][0] for i in range(len(ws)) if tuple(ws[i:i + len(key)]) == key] if key else []   # ponytail: short lines scan the whole show; fine at a few hundred per show
        hits = [h for h in found if abs(h - t) < 90 and h >= last]
        if hits and not p.startswith("♪"): t = int(min(hits, key=lambda h: abs(h - t)))
        t = max(t, last); last = t
        out.append((t, p))
    return out


TOKS = lambda s: [x for x in (re.sub(r"[^a-z0-9]", "", y.lower()) for y in s.split()) if x]


def spans(groups, W, est):
    """[start, end] seconds of each group of words (a paragraph or a transcript line): its first word's start and last
    word's end in the heard words W ([[start, end, word], ...], research/words/), matched in order. None where fewer
    than two of its words were heard, or the match lands over 45 s from its estimated time est[i] (a wrong place)."""
    import difflib
    flat, owner = [], []
    for g, s in enumerate(groups):
        for k, w in enumerate(TOKS(s)): flat.append(w); owner.append((g, k))
    heard = [(TOKS(w[2]) or [""])[0] for w in W]
    at = {}   # (group, word index) -> heard word index
    for a, b, n in difflib.SequenceMatcher(None, flat, heard, autojunk=False).get_matching_blocks():
        for q in range(n): at[owner[a + q]] = b + q
    out = []
    for g, s in enumerate(groups):
        n = len(TOKS(s)); ks = [k for k in range(n) if (g, k) in at]
        if len(ks) < 2: out.append(None); continue
        s0 = W[at[(g, ks[0])]][0] - ks[0] / WPS        # words before the first one heard: at Sherwin's pace
        s1 = W[at[(g, ks[-1])]][1] + (n - 1 - ks[-1]) / WPS
        out.append([round(s0, 2), round(s1, 2)] if abs(s0 - est[g]) <= 45 else None)
    for g in range(1, len(out)):   # never start before the one before ends
        if out[g] and out[g - 1] and out[g][0] < out[g - 1][1]: out[g][0] = out[g - 1][1]; out[g][1] = max(out[g][1], out[g][0])   # (never ends before it starts)
    return out


def songs(paras, psp, blocks):
    """Sung words are often misheard, so a lyric paragraph's matched words can start late (AMV 9: 8 s). Where the
    singing's own start/stop (music_timings2: voice loudness) is within 20 s, the paragraph runs from the earlier
    start to the later stop: lit a little early in the song's intro rather than late."""
    out = [list(sp) if sp else None for sp in psp]
    for i, p in enumerate(paras):
        if not p.startswith("♪") or not out[i]: continue
        near = [b for b in blocks if b.get("lyrics_start") and abs(b["lyrics_start"] - out[i][0]) <= 20]
        if not near: continue
        b = min(near, key=lambda b: abs(b["lyrics_start"] - out[i][0]))
        out[i][0] = max(min(out[i][0], b["lyrics_start"]), out[i - 1][1] if i and out[i - 1] else 0)
        if b.get("lyrics_end") and abs(b["lyrics_end"] - out[i][1]) <= 20: out[i][1] = max(out[i][1], b["lyrics_end"])
    return out


def voiced(paras, psp, v, bin=0.002, quiet=90, loud=90):   # loud=120 skipped quietly said words (AMV 34: 3.4 s of "As I crossed the bridge")
    """Whisper smears a paragraph's first words back over the music before them (AMV 9: lit at 54.4 s, said at 56.5 s,
    which Michael heard by ear). v is the voice track alone (music_env.py .voice.bin, 0-255 per 2 ms): where it is still
    truly quiet at a paragraph's start, the paragraph starts where the voice does, if real speech (over 60% of 0.15 s
    loud) follows within 0.3 s and comes before the paragraph's end. Spoken only: singing on old records sits too quietly
    in the voice track to trust (AMV 19's Eddie Cantor song jumped 47 s), and songs are marked by ear instead.
    A paragraph lit wholly while the voice is silent (AMV 42's closing "You've been listening", 5 s early over the outro
    music) moves whole to the voice that follows within 10 s, never past the next paragraph's start.
    Lit late works the same way back: where the voice is already going at the start, and it began after a real pause
    (0.3 s quiet) within the 3 s before, after the paragraph before ended, the paragraph starts there (AMV 32: "Someone
    was sleeping" said at 528.6, lit at 529.2). A start never jumps over more than 0.1 s of sound in either direction.
    Only spoken paragraphs; never before the paragraph before ends."""
    out = [list(sp) if sp else None for sp in psp]
    speech = lambda j, lim: any(sum(b >= loud for b in v[k:k + 75]) > 45 for k in range(j, min(j + 150, lim)))
    for i, (p, sp) in enumerate(zip(paras, out)):
        if not sp or p.startswith("♪"): continue
        a, z = int(sp[0] / bin), min(int(sp[1] / bin), len(v))
        if any(b >= quiet for b in v[a:a + 100]):   # voice already there (or within 0.2 s): did it start earlier, after a pause?
            prev = next((o[1] for o in reversed(out[:i]) if o), 0)
            lo, j, run = max(int(prev / bin), a - 1500, 0), a, 0
            while j > lo and run < 150:
                j -= 1; run = run + 1 if v[j] < quiet else 0
            if run < 150: continue   # no pause found: one run of speech, leave it
            j = next((k for k in range(j + run, a + 100) if v[k] >= quiet and speech(k, z)), None)
            if j is not None and j < a and sum(b >= quiet for b in v[j:a]) > 0: sp[0] = round(j * bin, 3)
            continue
        nxt = next((o[0] for o in out[i + 1:] if o), None)
        lim = z if any(b >= quiet for b in v[a:z]) else min(z + 5000, len(v), int(nxt / bin) if nxt is not None else len(v))
        j = next((j for j in range(a, lim) if v[j] >= quiet and speech(j, lim)), None)   # skips a lone breath or blip
        if j is None or sum(b >= quiet for b in v[a:j]) > 50: continue   # never past real (quiet) words: AMV 18, Old Number 12
        if j >= z: sp[1] = round(min(j * bin + sp[1] - sp[0], nxt if nxt is not None else 1e9), 3)   # wholly early: keep its length
        sp[0] = round(j * bin, 3)
    return out


def marked(paras, psp, marks, est):
    """The lyric paragraphs inside a song marked by ear run exactly from that song's start to its end: the first from
    its start, the last to its end, any between keeping their own heard times. A lyric paragraph never heard (no span)
    is placed by its estimated time est[i]. Marks with no lyric paragraph (instrumentals) change nothing."""
    out = [list(sp) if sp else None for sp in psp]
    for m in marks:
        a, z = m["start"], m["end"]
        clip = m.get("kind") == "clip"   # a speech clip in the music (AMV 9's Stalin speech): its spoken lines follow the mark, as sung ones do a song's
        ix = [i for i, p in enumerate(paras) if p.startswith("♪") != clip and (a - 3 if clip else a - 20) <= (out[i][0] if out[i] else est[i]) <= z]
        if not ix: continue
        for i in ix:
            s, e = out[i] if out[i] else (est[i], est[i])
            out[i] = [min(max(s, a), z), min(max(e, a), z)]
        out[ix[0]][0] = a; out[ix[-1]][1] = z
    return out


def moved(paras, psp, est, fixes):
    """Spoken paragraphs Michael dragged to where they're said ({key: first 40 characters, start}): the nearest paragraph
    with that opening starts there; the one before it ends by then."""
    out = [list(sp) if sp else None for sp in psp]
    for fx in fixes:
        ix = [i for i, p in enumerate(paras) if p[:40] == fx["key"] and not p.startswith("♪")]
        if not ix: continue
        i = min(ix, key=lambda i: abs((out[i][0] if out[i] else est[i]) - fx["start"])); s = fx["start"]
        out[i] = [s, out[i][1] if out[i] and out[i][1] > s else s + max(1.0, len(paras[i].split()) / WPS)]
        if i and out[i - 1] and out[i - 1][1] > s: out[i - 1][1] = max(out[i - 1][0], s)
    return out


def edited(paras, psp, edits, adds):
    """Michael's script fixes from the song marker. edits: [{key: first 40 characters as found, at: its second, text}],
    the nearest paragraph with that opening gets the new text, keeping its timing ("" deletes it: AMV 9's "The Stalwarts",
    a mishearing of the Russian singing). adds: [{start, text}], a new paragraph from start, for as long as its words take.
    psp None: no timing to carry. Returns (paras, psp), in time order."""
    paras, psp = list(paras), (list(psp) if psp is not None else None)
    gone, used = set(), set()
    for e in edits:
        ix = [i for i, (t, p) in enumerate(paras) if p[:40] == e["key"] and i not in used]
        if not ix: continue
        i = min(ix, key=lambda i: abs(paras[i][0] - e.get("at", paras[i][0]))); used.add(i)
        if e.get("text", "").strip(): paras[i] = (paras[i][0], e["text"].strip())
        else: gone.add(i)
    keep = [i for i in range(len(paras)) if i not in gone]
    paras = [paras[i] for i in keep]; psp = [psp[i] for i in keep] if psp is not None else None
    for a in adds:   # slotted in before the first paragraph that starts after it (never reorders the script's own)
        s, txt = float(a["start"]), a["text"].strip()
        if not txt: continue
        k = next((i for i in range(len(paras)) if (psp[i][0] if psp is not None and psp[i] else paras[i][0]) > s), len(paras))
        paras.insert(k, (int(s), txt))
        if psp is not None: psp.insert(k, [round(s, 3), round(s + max(1.0, len(txt.split()) / WPS), 3)])
    return paras, psp


def add_lyrics(paras, marks):
    """A song marked by ear with its words typed in ("lyric") but no lyric paragraph in the script gets one, at its start."""
    for m in marks:
        if m.get("lyric", "").strip() and not any(p.startswith("♪") and m["start"] - 20 <= t <= m["end"] for t, p in paras):
            paras = paras + [(int(m["start"]), "♪ " + m["lyric"].strip().lstrip("♪").strip())]
    return sorted(paras, key=lambda x: x[0])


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
        paras = retime(lines, turns(paragraphs(lines, quote_hold=hold)))
        names.RULES = keep
        sm = os.path.join(HERE, "songs", f[:-4] + ".json")   # Michael's marks (song_marker.py) win over everything found
        sj = json.load(open(sm, encoding="utf-8")) if os.path.exists(sm) else {}
        marks, fixes = sj.get("marks", []), sj.get("paras", [])
        paras = add_lyrics(paras, marks)
        # the read-along card's anchors: each transcript line's second and first three words, so the highlight is placed
        # between them instead of spread evenly over a paragraph (measured: typical lag 0.9 s -> 0.4 s, worst tenth 8.6 s -> 2.6 s)
        wf = os.path.join(HERE, "words", f[:-4] + ".json")   # heard words (align_words.py): exact times
        W = json.load(open(wf, encoding="utf-8")) if os.path.exists(wf) and not os.environ.get("AMV_NO_SYNC") else None   # AMV_NO_SYNC=1: release without exact timing
        lsp = spans([ln for _, ln in lines], W, [t for t, _ in lines]) if W else [None] * len(lines)
        with open(os.path.join(DST, name_for(f) + ".times"), "w", encoding="utf-8", newline="\n") as o:   # milliseconds
            for (t, ln), sp in zip(lines, lsp):
                w = TOKS(ln)[:3]
                if len(w) == 3 and not ln.startswith("♪"): o.write("%d\t%s\n" % (round(sp[0] * 1000) if sp else t * 1000, " ".join(w)))
        # tight timing: each paragraph from its first word to its last, so nothing is lit through the music between
        # (or before the first word, or after the last). One line per paragraph, "start ms<TAB>end ms" (-1: not heard)
        sync = os.path.join(DST, name_for(f) + ".sync")
        if W:
            psp = spans([p for _, p in paras], W, [t for t, _ in paras])
            mf = os.path.join(HERE, "music2", f[:-4] + ".json")   # where the singing starts and stops, heard on the voice track
            psp = songs([p for _, p in paras], psp, json.load(open(mf, encoding="utf-8")) if os.path.exists(mf) else [])
            vf = os.path.join(HERE, "songs", "env", f[:-4] + ".voice.bin")   # the voice alone (music_env.py; gitignored, built on this PC)
            if os.path.exists(vf): psp = voiced([p for _, p in paras], psp, open(vf, "rb").read())
            psp = marked([p for _, p in paras], psp, marks, [t for t, _ in paras])
            psp = moved([p for _, p in paras], psp, [t for t, _ in paras], fixes)
        paras, psp = edited(paras, psp if W else None, sj.get("edits", []), sj.get("adds", []))   # Michael's script fixes in the song marker
        with open(os.path.join(DST, name_for(f) + ".txt"), "w", encoding="utf-8", newline="\n") as o:
            for t, p in paras: o.write("%d\t%s\n" % (t, p))
        if W:
            for a, b in zip(psp, psp[1:]):   # a song's tail running into the next spoken line ends when he speaks (AMV 37: 7 s both lit)
                if a and b and a[1] > b[0]: a[1] = max(a[0], b[0])
            with open(sync, "w", encoding="utf-8", newline="\n") as o:
                for sp in psp: o.write("%d\t%d\n" % ((round(sp[0] * 1000), round(sp[1] * 1000)) if sp else (-1, -1)))
        elif os.path.exists(sync): os.remove(sync)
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
    p = paragraphs([(i * 4, "Word " * 4 + "end. More " + "word " * 4 + "and") for i in range(25)] + [(100, "Fin.")])   # 11 words a line, every 4 s
    assert all(abs(t - 4 * sum(len(y.split()) for _, y in p[:n]) / 11) <= 2 for n, (t, _) in enumerate(p)), p   # a long run split mid-line starts at its own first words' time (was the next line's)
    p = turns([(0, '"Skate?" I said. "Yes." "Why?" she asked.'), (10, "Next.")])
    assert p == [(0, '"Skate?" I said. "Yes."'), (5, '"Why?" she asked.'), (10, "Next.")], p   # new speaker, new paragraph
    p = turns([(0, 'She sat. "One thing," she said. "Yes?" I said. "Whales," she said. "Oh." I sat.'), (20, "Next.")])
    assert [x for _, x in p] == ['She sat. "One thing," she said.', '"Yes?" I said.', '"Whales," she said. "Oh." I sat.', "Next."], p   # an unattributed quote stays with the one before
    L = [(0, '"And when," I asked, "would it end?" "Oh, it need'), (4, 'never end," he said.'), (60, "Later.")]
    p = retime(L, turns(paragraphs(L)))
    assert [t for t, _ in p] == [0, 2, 60], p   # the answer is said at 2 s, not halfway to the next paragraph (30 s)
    p = retime([(0, '"Visit Ironsides."'), (3, '"Sorry?"'), (5, '"A ship."'), (40, "Later.")], [(0, '"Visit Ironsides."'), (9, '"Sorry?"'), (20, '"A ship."'), (40, "Later.")])
    assert [t for t, _ in p] == [0, 3, 5, 40], p   # short lines are found too
    W = [[2.9, 3.8, "Count"], [3.8, 4.1, "down"], [4.1, 4.5, "blast"], [30.0, 31.0, "yo"], [31.0, 31.5, "ho"], [60.2, 60.5, "Then"], [60.5, 61.0, "quiet."]]
    assert spans(["Count down for blast.", "♪ Yo ho.", "Then quiet."], W, [0, 20, 60]) == [[2.9, 4.5], [30.0, 31.5], [60.2, 61.0]], "first word to last"
    assert spans(["Then quiet.", "Elsewhere."], W, [0, 99]) == [None, None], "too far from the estimate, or not heard"
    s = songs(["Said.", "♪ How long", "Then."], [[0, 10], [1100.3, 1130], [1140, 1150]], [{"lyrics_start": 1092.3, "lyrics_end": 1133}])
    assert s == [[0, 10], [1092.3, 1133], [1140, 1150]], s   # a song starts where the singing does, not at its first recognised word
    assert songs(["♪ A"], [[50, 60]], [{"lyrics_start": 5}]) == [[50, 60]]   # 45 s away: another song, left alone
    v = bytes([0] * 1000 + [200] * 500 + [0] * 500 + [100] * 30 + [0] * 300 + [200] * 400)   # silent 2 s, voice 1 s, silent, blip at 4.0, voice at 4.66 s
    assert voiced(["A", "B", "C", "D", "E", "♪ F"], [[0.4, 3.0], [3.1, 5.0], [2.05, 3.5], [3.1, 3.9], None, [0.4, 3.0]], v) == [[2.0, 3.0], [4.66, 5.0], [2.05, 3.5], [3.1, 3.9], None, [0.4, 3.0]]   # starts move to the voice, past a lone blip; never past the end; already talking, or never heard, or sung: left alone
    assert voiced(["A", "B"], [[0.4, 1.0], [2.9, 3.0]], v) == [[2.0, 2.6], [2.9, 3.0]]   # lit wholly before the voice: moves whole to it
    assert voiced(["A", "B"], [[0.4, 1.0], [1.5, 2.9]], v) == [[0.4, 1.0], [2.0, 2.9]]   # but never past the next paragraph's start
    assert voiced(["A"], [[2.4, 3.0]], v) == [[2.0, 3.0]]   # lit late: back to where the voice began after the pause
    assert voiced(["A", "B"], [[0.5, 2.2], [2.4, 3.0]], v) == [[2.0, 2.2], [2.4, 3.0]]   # mid-speech, no pause since the one before: left
    assert voiced(["A"], [[0.4, 3.0]], bytes([0] * 200 + [95, 40] * 150 + [0] * 500 + [200] * 500)) == [[0.4, 3.0]]   # quiet words before the loud ones: not jumped over
    m = marked(["Said.", "♪ Song"], [[0, 10], [101.2, 130]], [{"start": 100.25, "end": 133.9}], [0, 100])
    assert m == [[0, 10], [100.25, 133.9]], m   # marked by ear: exact
    m = marked(["♪ Verse", "♪ Chorus"], [[101, 110], [115, 125]], [{"start": 100, "end": 130}], [100, 115])
    assert m == [[100, 110], [115, 130]], m   # two verses in one song: no overlap (was both [100, 130])
    m = marked(["Said.", "♪ Unheard"], [[0, 10], None], [{"start": 100, "end": 130}], [0, 105])
    assert m == [[0, 10], [100, 130]], m   # a lyric paragraph never heard still gets the marked song (was left dark)
    assert marked(["Said."], [[0, 10]], [{"start": 1, "end": 5}], [0]) == [[0, 10]]   # instrumental: changes nothing
    m = marked(["The Stalwarts", "Comrade Stalin...", "You're listening."], [None, None, [56.5, 63]], [{"start": 8, "end": 17, "kind": "clip"}], [0, 7, 56])
    assert m == [None, [8, 17], [56.5, 63]], m   # a speech clip times the unheard line in it, and nothing else
    m = moved(["Intro.", "You're listening.", "You're listening."], [[0, 56], [54, 60], [900, 905]], [0, 54, 900], [{"key": "You're listening.", "start": 56.6}])
    assert m == [[0, 56], [56.6, 60], [900, 905]], m   # the nearer of two same openings moves; the one before already ends in time
    m = moved(["Intro.", "Said here."], [[0, 70], None], [0, 54], [{"key": "Said here.", "start": 56.6}])
    assert m[0] == [0, 56.6] and m[1][0] == 56.6 and m[1][1] > 56.6, m   # unheard paragraph gets a span; the one before stops for it
    P, Q = edited([(0, "The Stalwarts"), (7, "Comrade."), (56, "You're lisening."), (70, "Later.")], [None, [8, 9], [56.5, 63], [70, 80]],
                  [{"key": "The Stalwarts", "at": 0, "text": ""}, {"key": "You're lisening.", "at": 56, "text": "You're listening."}], [{"start": 65.0, "text": "Added here."}])
    assert P == [(7, "Comrade."), (56, "You're listening."), (65, "Added here."), (70, "Later.")] and Q == [[8, 9], [56.5, 63], [65.0, 66.0], [70, 80]], (P, Q)   # delete, fix (keeps timing), add in order
    assert edited([(0, "A.")], None, [{"key": "A.", "at": 0, "text": ""}], [])[0] == []   # no timing: text only
    p = add_lyrics([(0, "Said."), (200, "Later.")], [{"start": 100.4, "end": 130, "lyric": "La la / la"}, {"start": 150, "end": 160}])
    assert p == [(0, "Said."), (100, "♪ La la / la"), (200, "Later.")], p   # a song missing from the script gets its words
    assert add_lyrics([(100, "♪ Song")], [{"start": 99, "end": 130, "lyric": "Song"}]) == [(100, "♪ Song")]   # already there: not doubled
    assert name_for("AMV09.txt") =="amv_9" and name_for("amv_thebellwetherdispatch1.txt") == "amv_thebellwetherdispatch1"
    print("ok")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
