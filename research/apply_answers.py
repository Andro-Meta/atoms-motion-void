"""Put answers from the app's "Fill the gaps" tool into the proofread transcripts (research/fixed).
usage: python research/apply_answers.py fix_answers.json      (pulled from the phone: Android/data/com.sherwinsleeves.amv/files)
Plain answers replace that [unclear]; "§" answers replace the whole sentence around it (which may span several lines).
"" (can't tell) and spelling confirmations change nothing. Writes research/answers_log.json; self-check: --test"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_fixes as F
HERE = os.path.dirname(os.path.abspath(__file__))
STAMP = re.compile(r"^\[(\d+):(\d\d)\] ?(.*)$")
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())

def file_for(ep):
    n = ep.split(":", 1)[1]
    return "AMV%02d.txt" % int(n) if n.isdigit() and 9 <= int(n) <= 24 else "amv_%s.txt" % n

def fill_gap(lines, t, k, answer):
    """Replace the k-th [unclear] on the line stamped t."""
    for i, l in enumerate(lines):
        m = STAMP.match(l)
        if m and int(m.group(1)) * 60 + int(m.group(2)) == t and l.count("[unclear]") > k:
            parts = l.split("[unclear]")
            lines[i] = "[unclear]".join(parts[:k + 1]) + answer + "[unclear]".join(parts[k + 1:])
            return True
    return False

def fill_sentence(lines, t, old, new):
    """Find the old sentence (with [unclear] as a wildcard, first word may be cut short) near time t and replace it."""
    words = []   # (line index, position in that line's word list, word)
    split = []
    for i, l in enumerate(lines):
        m = STAMP.match(l)
        split.append((m.group(0)[:m.start(3)], m.group(3).split(" ")) if m else None)
        if m:
            for j, w in enumerate(m.group(3).split(" ")): words.append((i, j, w))
    want = [norm(w) if w != "…" else None for w in old.split()]
    want = [w for w in want if w != ""]
    best = None
    for s in range(len(words)):
        ok, a, b = True, s, 0
        while b < len(want) and a < len(words):
            w = norm(words[a][2])
            if words[a][2] == "[unclear]" or w == "unclear": a += 1; b += 1 if want[b] is None else 0; continue
            if w == "": a += 1; continue
            if want[b] is None: b += 1; continue
            if w == want[b] or (b == 0 and w.endswith(want[b])): a += 1; b += 1
            else: ok = False; break
        if ok and b == len(want):
            m = STAMP.match(lines[words[s][0]]); lt = int(m.group(1)) * 60 + int(m.group(2))
            if best is None or abs(lt - t) < best[2]: best = (s, a, abs(lt - t))
    if best is None: return False
    s, e = best[0], best[1]
    (i0, j0, _), (i1, j1, _) = words[s], words[e - 1]
    for i in range(i0, i1 + 1):
        pre, ws = split[i]
        lo = j0 if i == i0 else 0
        hi = j1 + 1 if i == i1 else len(ws)
        keep = ws[:lo] + ([new] if i == i0 else []) + ws[hi:]
        split[i] = (pre, keep)
    for i in range(i0, i1 + 1):
        pre, ws = split[i]
        lines[i] = (pre + " ".join(w for w in ws if w)).rstrip()
    return True

def fill_diff(lines, t, shown, mine):
    """Change only the words that differ between what the app showed (`shown`, "…" = the gap) and what was typed.
    The shown passage is found in the transcript near time t; untouched words keep their lines and timestamps."""
    import difflib
    words = []   # (line index, word index) for every transcript word
    split = []
    for i, l in enumerate(lines):
        m = STAMP.match(l)
        split.append([m.group(0)[:m.start(3)], m.group(3).split(" ")] if m else None)
        if m:
            for j, w in enumerate(split[-1][1]): words.append((i, j))
    word = lambda k: split[words[k][0]][1][words[k][1]]
    two = lambda x: re.sub(r"(?<=\s)…(?=…)|^…(?=…)", "… ", x)   # "……" = two gaps side by side
    o = two(shown).split(); n = two(mine).split()   # a standalone "…" is the gap; "award…" is Sean trailing off
    key = lambda w: "…" if w.strip(".,;:!?\"'”’") in ("…", "[unclear]") else norm(w)   # the gap, however punctuation hugs it
    ok_ = [k for k in (key(w) for w in o) if k != ""]
    o = [w for w in o if key(w) != ""]
    n = [w for w in n if key(w) != ""]   # "&", "—": no letters to line up on either side
    best = None
    for s0 in range(len(words)):
        pos, a, b = [], s0, 0
        while b < len(ok_) and a < len(words):
            w = key(word(a))
            if w == "": a += 1; continue
            if w == ok_[b] or (b == 0 and ok_[b] != "…" and w.endswith(ok_[b])): pos.append(a); a += 1; b += 1
            else: break
        if b == len(ok_):
            m = STAMP.match(lines[words[s0][0]]); lt = int(m.group(1)) * 60 + int(m.group(2))
            if best is None or abs(lt - t) < best[1]: best = (pos, abs(lt - t))
    if best is None: return False
    pos = best[0]
    exact = lambda w: "…" if key(w) == "…" else w   # punctuation and capitals count as changes too
    ops = difflib.SequenceMatcher(None, [exact(w) for w in o], [exact(w) for w in n], autojunk=False).get_opcodes()
    end = lambda w: re.search(r"[.!?…][\"”’']?$", w)
    if ops and ops[-1][0] == "delete" and ops[-1][2] == len(o) and (ops[-1][1] == 0 or end(o[ops[-1][1] - 1])):
        ops = ops[:-1]   # whole sentences left off the end of the box: not edited, keep them
    # words removed at the start are not spoken: they go (Old Number 8 20:13)
    for tag, i1, i2, j1, j2 in reversed(ops):
        if tag == "equal": continue
        new = " ".join(n[j1:j2])
        if i1 < i2:   # replace or delete: new words go where the first old one was
            for k, at in enumerate(pos[i1:i2]):
                li, wi = words[at]; split[li][1][wi] = new if k == 0 else ""
        else:         # pure insertion: after the word before it
            li, wi = words[pos[i1 - 1]] if i1 > 0 else words[pos[0]]
            split[li][1][wi] = (split[li][1][wi] + " " + new) if i1 > 0 else (new + " " + split[li][1][wi])
    for i, v in enumerate(split):
        if v: lines[i] = (v[0] + " ".join(w for w in v[1] if w)).rstrip()
    return True

def main(path):
    answers = json.load(open(path, encoding="utf-8"))
    answers.sort(key=lambda a: -int(a["key"].rsplit("#", 1)[1]) if re.search(r"#\d+$", a["key"]) else 0)   # later gaps on a line first, so earlier ones keep their count
    items = {i["key"]: i for i in json.load(open(os.path.join(HERE, "..", "assets", "fixes.json"), encoding="utf-8"))["items"]}
    log, files = [], {}
    for a in answers:
        key, ans = a["key"], a["answer"]
        it = items.get(key)
        if not ans or "@word:" in key or it is None:
            log.append({"key": key, "answer": ans, "result": "no change" if it else "item gone"}); continue
        fn = os.path.join(HERE, "fixed", file_for(it["ep"]))
        lines = files.setdefault(fn, open(fn, encoding="utf-8").read().split("\n"))
        if ans.startswith("§") and a.get("orig"):
            ok = fill_diff(lines, it["line"], a["orig"], ans[1:])
        elif ans.startswith("§"):
            sb = it["before"]; mm = list(re.finditer(r"[.!?…][\"”’']?(\s|$)", sb))
            sb = sb[mm[-1].end():] if mm and mm[-1].end() < len(sb) else (sb if not mm else "")
            ma = re.search(r"[.!?…][\"”’']?(\s|$)", it["after"])
            sa = it["after"][:ma.end()].strip() if ma else it["after"]
            old = (sb + " … " + sa).strip()
            ok = fill_sentence(lines, it["line"], old, ans[1:])
        else:
            ok = fill_gap(lines, it["line"], int(key.rsplit("#", 1)[1]), ans)
        log.append({"key": key, "answer": ans, "result": "applied" if ok else "NOT FOUND"})
    for fn, lines in files.items(): open(fn, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    json.dump(log, open(os.path.join(HERE, "answers_log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in log: print("%-28s %-10s %s" % (r["key"], r["result"], r["answer"][:70]))

def test():
    L = ["[00:01] the cat [unclear] and [unclear] sat", "[00:05] on the mat."]
    assert fill_gap(L, 1, 1, "dog") and L[0] == "[00:01] the cat [unclear] and dog sat", L
    L = ["[00:01] He said the [unclear] was", "[00:04] red. Then he left."]
    assert fill_sentence(L, 1, "e said the … was red.", "She said the barn was red.") and L == ["[00:01] She said the barn was red.", "[00:04] Then he left."], L
    L = ["[00:01] It looks it. It's", "[00:05] [unclear] disturbing on all", "[00:08] this about his status."]
    assert fill_diff(L, 1, "It looks it. It's … disturbing on all this about his status.", "Look at it. It's always disturbing. One wonders about his status.")
    assert L == ["[00:01] Look at it. It's", "[00:05] always disturbing. One wonders", "[00:08] about his status."], L
    L = ["[00:01] All black. I [unclear] and strolled.", "[00:05] A diner, a grocer. Next."]
    assert fill_diff(L, 1, "All black. I … and strolled. A diner, a grocer.", "All broken, and strolled.")
    assert L == ["[00:01] All broken, and strolled.", "[00:05] A diner, a grocer. Next."], L
    L = ["[00:01] And that Prime Minister... That [unclear]\"", "[00:05] Everyone's right."]
    assert fill_diff(L, 1, "And that Prime Minister... That … \" Everyone's right.", "Everyone's right...")
    assert L == ["[00:01]", "[00:05] Everyone's right..."], L
    L = ["[00:01] I hate them. [unclear] [unclear], I hate them so much."]
    assert fill_diff(L, 1, "I hate them. ……, I hate them so much.", "I hate them so much.")
    assert L == ["[00:01] I hate them so much."], L
    print("ok")

if __name__ == "__main__":
    test() if sys.argv[1:] == ["--test"] else main(sys.argv[1])
