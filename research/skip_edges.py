"""Set every skip's edges from the audio itself, not the script's timestamps (which can be 1-4 s off).
Around each edge the voice is separated (Demucs) and transcribed with word times (Whisper). The skip starts 0.5 s after
the last words of the narration line before it are heard, and lands 0.5 s before the first words of the line after.
If the line before is still being said after the landing point, the skip is dropped. -> research/skip_edges.json,
which make_sound.py applies.   usage: python research/skip_edges.py <folder with the episode mp3s>"""
import glob, json, os, subprocess, sys
import numpy as np
import difflib, re
from music_timings import lines, blocks, audio_for, TOK, HERE

def norm(t): return re.sub(r"[^a-z0-9]+", "", t.lower())

def find_text(W, target, last):
    """Time where the heard words best match `target` (a line's last or first ~30 letters), letter by letter, so a
    mishearing ("shown in sleeves" for "Sherwin Sleeves") still matches. End of the match if last, else its start."""
    tg = norm(target); best = (0.0, None)
    for i in range(len(W)):
        txt = ""
        for j in range(i, len(W)):
            txt += norm(W[j]["word"])
            if len(txt) >= len(tg) * 0.7:
                r = difflib.SequenceMatcher(None, txt, tg).ratio()
                if r > best[0]: best = (r, W[j]["end"] if last else W[i]["start"])
            if len(txt) > len(tg) * 1.4: break
    return best[1] if best[0] >= 0.6 else None
from make_sound import app_id

def main(folder):
    import torch, torchaudio, whisper
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    sep = get_model("htdemucs").cuda().eval(); VOC = sep.sources.index("vocals")
    model = whisper.load_model("medium.en", device="cuda")
    def words(mp3, a, b):
        a = max(0, a)
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(a), "-t", str(b - a), "-i", mp3, "-ac", "2", "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout
        mix = torch.from_numpy(np.frombuffer(raw, np.float32).copy().reshape(-1, 2).T)
        if mix.shape[1] < 44100: return []
        with torch.no_grad(): v = apply_model(sep, mix[None].cuda(), split=True, overlap=0.25, progress=False)[0][VOC].mean(0)
        v16 = torchaudio.functional.resample(v.cpu(), 44100, 16000).numpy().astype(np.float32)
        r = model.transcribe(v16, fp16=True, language="en", word_timestamps=True, condition_on_previous_text=False, temperature=0.0)
        n = len(v16) // 800                                    # voice loudness every 50 ms
        db = 20 * np.log10(np.sqrt((v16[:n * 800].reshape(n, 800) ** 2).mean(1)) + 1e-9)
        words.voiced = (db > max(-45.0, float(np.percentile(db, 95)) - 30)), a
        return [dict(w, start=a + w["start"], end=a + w["end"]) for s in r["segments"] for w in s.get("words", [])]
    def edge(t, forward):
        """From a word time, follow the voice while it keeps going (gaps under 0.3 s), at most 2.5 s: where he really
        starts (backwards) or stops (forwards). Whisper's word times can be 2 s off; the voice's loudness isn't."""
        vo, a = words.voiced; i = int((t - a) / 0.05); gap = 0; step = 1 if forward else -1; best = i
        for k in range(int(2.5 / 0.05)):
            j = i + step * k
            if j < 0 or j >= len(vo): break
            if vo[j]: best, gap = j, 0
            else:
                gap += 1
                if gap > 6: break
        return a + (best + (1 if forward else 0)) * 0.05
    S = json.load(open(os.path.join(HERE, "..", "assets", "sound.json"), encoding="utf-8"))
    out_p = os.path.join(HERE, "skip_edges.json")
    out = json.load(open(out_p, encoding="utf-8")) if os.path.exists(out_p) else {}
    for f in sorted(glob.glob(os.path.join(HERE, "music2", "*.json"))):
        name = os.path.basename(f)[:-5]; key = app_id(name)
        if key in out or key not in S: continue
        mp3 = audio_for(folder, name); L = lines(os.path.join(HERE, "fixed", name + ".txt")); B = blocks(L); res = {}
        for st in S[key]["m"]:
            f0, f1 = st[2], st[3]
            if f0 < 0: continue
            k = next((i for i, (b, a_, lyr) in enumerate(B) if (L[b][0] if b is not None else 0) <= f0 and (a_ is None or L[a_][0] >= f1)), None)
            if k is None: continue
            b, a_, _ = B[k]
            new0, new1 = f0, f1
            if b is not None:
                W = words(mp3, f0 - 12, max(f0 + 6, min(f1 + 2, f0 + 60)))   # the line can run on inside the skip
                e = find_text(W, L[b][1][-30:], True)
                if e is not None: new0 = max(f0, edge(e, True) + 0.4)
            if a_ is not None:
                W = words(mp3, min(f1 - 8, max(new0, f1 - 60)), f1 + 8)       # ...or start inside it
                s = find_text(W, L[a_][1][:30], False)
                if s is not None: new1 = min(f1, edge(s, False) - 0.4)
            res[str(f0)] = [round(new0, 1), round(new1, 1)] if new1 - new0 >= 4 else None
            print(name, f0, f1, "->", res[str(f0)], flush=True)
        out[key] = res
        json.dump(out, open(out_p, "w", encoding="utf-8"), indent=0)   # resumable, one episode at a time
    print("ALL DONE")

if __name__ == "__main__":
    W = [{"word": w, "start": i, "end": i + 0.5} for i, w in enumerate("correcting the world, is shown in sleeves. Then music".split())]
    assert find_text(W, '"is Sherwin Sleeves."', True) == 6.5, find_text(W, '"is Sherwin Sleeves."', True)
    main(sys.argv[1])
