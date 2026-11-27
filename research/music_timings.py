"""Exact music and lyric timings for every song and instrumental stretch (sleep plan, step 1).
For each block of music in a transcript (a run of ♪ lyric lines, or a gap of 8 s+ between narration lines), transcribe a
window of the audio with word timings and find: where Sherwin's narration stops (the last words of the line before),
where singing starts and ends (the first/last words of the lyric lines), and where narration resumes (the first words
of the line after). Music presence in a gap is checked by its loudness. -> research/music/<name>.json
usage: python research/music_timings.py <folder with the episode mp3s>     (resumable; one file per episode)"""
import difflib, glob, json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
TOK = lambda s: re.findall(r"[a-z0-9']+", s.lower())
STAMP = re.compile(r"^\[(\d+):(\d\d)\]\s?(.*)$")
WPS = 2.6

def lines(path):
    out = []
    for l in open(path, encoding="utf-8").read().split("\n")[3:]:
        m = STAMP.match(l)
        if m and m.group(3).strip(): out.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3).strip()))
    return out

def blocks(L):
    """(index of narration line before, index of narration line after, [lyric line indexes]) for each music block."""
    out, i = [], 0
    while i < len(L):
        if L[i][1].startswith("♪"):
            j = i
            while j < len(L) and L[j][1].startswith("♪"): j += 1
            out.append((i - 1 if i > 0 else None, j if j < len(L) else None, list(range(i, j)))); i = j; continue
        if i + 1 < len(L) and not L[i + 1][1].startswith("♪"):
            spoken = len(L[i][1].split()) / WPS
            if L[i + 1][0] - L[i][0] - spoken >= 8: out.append((i, i + 1, []))
        i += 1
    return out

def find(words, ctx, last):
    """Time of the matched words: end of the last one (last=True) or start of the first."""
    hw = [(TOK(w["word"]) or [""])[0] for w in words]; best = (0, None)
    for k in range(len(hw) - len(ctx) + 1):
        r = difflib.SequenceMatcher(None, hw[k:k + len(ctx)], ctx).ratio()
        if r > best[0] + 1e-9 and r >= 0.6: best = (r, k)
    if best[1] is None: return None
    k = best[1]
    return words[k + len(ctx) - 1]["end"] if last else words[k]["start"]

def pcm(mp3, a, dur, sr=16000):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(a), "-t", str(dur), "-i", mp3, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def audio_for(folder, name):
    m = re.match(r"AMV0?(\d+)$", name)
    for c in ([f"amv{int(m.group(1)):02d}.mp3"] if m else []) + [name + ".mp3"]:
        if os.path.exists(os.path.join(folder, c)): return os.path.join(folder, c)

def main(folder):
    import whisper
    model = whisper.load_model("medium.en", device="cuda")
    outdir = os.path.join(HERE, "music"); os.makedirs(outdir, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(HERE, "fixed", "*.txt"))):
        name = os.path.basename(f)[:-4]; out = os.path.join(outdir, name + ".json")
        if os.path.exists(out): continue
        mp3 = audio_for(folder, name); L = lines(f); res = []
        for b, a_, lyr in blocks(L):
            t0 = L[b][0] if b is not None else 0
            t1 = (L[a_][0] + 8) if a_ is not None else (L[lyr[-1]][0] + 30 if lyr else t0 + 30)
            t1 = min(t1, t0 + 900)
            x = pcm(mp3, t0, t1 - t0)
            if len(x) < 16000: continue
            r = model.transcribe(x, fp16=True, language="en", word_timestamps=True, condition_on_previous_text=False)
            W = [w for s in r["segments"] for w in s.get("words", [])]
            T = lambda v: None if v is None else round(t0 + v, 2)
            n_end = T(find(W, TOK(L[b][1])[-4:], True)) if b is not None else 0.0
            n_resume = T(find(W, TOK(L[a_][1])[:4], False)) if a_ is not None else None
            l_start = T(find(W, TOK(L[lyr[0]][1].lstrip("♪ "))[:3], False)) if lyr else None
            l_end = T(find(W, TOK(L[lyr[-1]][1])[-3:], True)) if lyr else None
            if lyr and l_start is None: l_start = float(L[lyr[0]][0])
            if lyr and l_end is None: l_end = float(L[lyr[-1]][0] + 4)
            # loudness of the stretch with no narration: is there music in it at all?
            s0 = (n_end if n_end is not None else t0) - t0; s1 = (n_resume if n_resume is not None else t1) - t0
            seg = x[int(max(0, s0) * 16000):int(max(s0 + 1, s1) * 16000)]
            db = float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)) if len(seg) else -99.0
            label = next((m.group(1) for k in lyr for m in [re.match(r"♪\s*\[([^\]]+)\]", L[k][1])] if m), None)
            res.append({"narration_end": n_end, "lyrics_start": l_start, "lyrics_end": l_end, "narration_resume": n_resume,
                        "sung": bool(lyr), "label": label, "gap_db": round(db, 1),
                        "script_times": [L[b][0] if b is not None else None, L[a_][0] if a_ is not None else None]})
        json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(name, len(res), "blocks", flush=True)
    print("ALL DONE")

if __name__ == "__main__":
    main(sys.argv[1])
