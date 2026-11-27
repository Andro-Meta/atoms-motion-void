"""Second pass on the music timings (sleep plan, step 1), using the music and the voice separated (Demucs).
For each music block from music_timings.blocks(): the voice track is transcribed with word timings to find where
Sherwin stops and speaks again; the music track's loudness shows where the music starts and ends; the voice track's
loudness between them shows where singing starts and ends. -> research/music2/<name>.json (resumable)
Each block also gets the skip a sleep listener would hear: from just after the music starts to just before it ends,
never crossing narration.
usage: python research/music_timings2.py <folder with the episode mp3s>"""
import glob, json, os, sys
import numpy as np
from music_timings import lines, blocks, find, audio_for, TOK, HERE, WPS

FR = 0.25          # loudness frame, seconds
ONLY = sys.argv[2:]   # optional: just these episodes (file names), for a test run

def env(x, sr):
    n = int(FR * sr); k = len(x) // n
    return 20 * np.log10(np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-9)

def first_on(db, thr, a, b):
    """Time of the first frame >= thr in [a, b) seconds, holding for 1 s (so a click isn't music)."""
    hold = int(1 / FR)
    for i in range(max(0, int(a / FR)), min(len(db) - hold, int(b / FR))):
        if (db[i:i + hold] >= thr).all(): return i * FR
    return None

def last_on(db, thr, a, b):
    hold = int(1 / FR)
    for i in range(min(len(db) - 1, int(b / FR)), max(hold, int(a / FR)), -1):
        if (db[i - hold + 1:i + 1] >= thr).all(): return (i + 1) * FR
    return None

def skip_for(r):
    """The stretch a skip jumps over: 1 s after the music starts to 1.5 s before it ends, inside the narration gap."""
    a = max(x for x in (r["narration_end"], r["music_start"]) if x is not None) + 1.0
    ends = [x for x in (r["music_end"], r["narration_resume"]) if x is not None]
    if not ends: return None
    b = min(ends) - 1.5
    return [round(a, 2), round(b, 2)] if b - a >= 4 else None

def main(folder):
    import torch, torchaudio, whisper, subprocess
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    sep = get_model("htdemucs").cuda().eval(); VOC = sep.sources.index("vocals")
    model = whisper.load_model("medium.en", device="cuda")
    outdir = os.path.join(HERE, "music2"); os.makedirs(outdir, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(HERE, "fixed", "*.txt"))):
        name = os.path.basename(f)[:-4]; out = os.path.join(outdir, name + ".json")
        if os.path.exists(out) or (ONLY and name not in ONLY): continue
        mp3 = audio_for(folder, name); L = lines(f); res = []
        for b, a_, lyr in blocks(L):
            t0 = max(0, (L[b][0] - 4) if b is not None else 0)
            t1 = min((L[a_][0] + 10) if a_ is not None else (L[lyr[-1]][0] + 40 if lyr else t0 + 40), t0 + 900)
            raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(t0), "-t", str(t1 - t0), "-i", mp3,
                                  "-ac", "2", "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout
            mix = torch.from_numpy(np.frombuffer(raw, np.float32).copy().reshape(-1, 2).T)
            if mix.shape[1] < 44100: continue
            with torch.no_grad(): src = apply_model(sep, mix[None].cuda(), split=True, overlap=0.25, progress=False)[0].cpu()
            voc = src[VOC].mean(0); acc = (src.sum(0) - src[VOC]).mean(0)
            v16 = torchaudio.functional.resample(voc, 44100, 16000).numpy().astype(np.float32)
            r = model.transcribe(v16, fp16=True, language="en", word_timestamps=True, condition_on_previous_text=False)
            W = [w for s in r["segments"] for w in s.get("words", [])]
            T = lambda v: None if v is None else round(t0 + v, 2)
            n_end = T(find(W, TOK(L[b][1])[-4:], True)) if b is not None else 0.0
            n_res = T(find(W, TOK(L[a_][1])[:4], False)) if a_ is not None else None
            if n_res is not None and n_end is not None and n_res <= n_end: n_res = None    # matched the wrong place
            adb, vdb = env(acc.numpy(), 44100), env(voc.numpy(), 44100)
            athr = max(-45.0, float(np.percentile(adb, 95)) - 25)                            # music present
            vthr = max(-40.0, float(np.percentile(vdb, 95)) - 20)                            # voice present
            # not heard: fall back to the script (line start + its spoken length; next line's start), never the music edge
            ge = (n_end if n_end is not None else (L[b][0] + len(L[b][1].split()) / WPS + 1 if b is not None else t0)) - t0
            gr = (n_res if n_res is not None else (L[a_][0] - 1 if a_ is not None else t1)) - t0
            m_s = first_on(adb, athr, max(0, ge - 3), gr); m_e = last_on(adb, athr, ge, gr + 3)
            row = {"narration_end": n_end, "narration_resume": n_res,
                   "music_start": T(max(m_s, ge) if m_s is not None else None),
                   "music_end": T(min(m_e, gr) if m_e is not None else None),
                   "sung": bool(lyr), "lyrics_start": None, "lyrics_end": None,
                   "label": next((L[k][1].split("]")[0].split("[", 1)[1] for k in lyr if L[k][1].startswith("♪ [")), None),
                   "script_times": [L[b][0] if b is not None else None, L[a_][0] if a_ is not None else None],
                   "music_db": round(float(np.percentile(adb[int(ge / FR):max(int(ge / FR) + 1, int(gr / FR))], 95)), 1)}
            if lyr:
                row["lyrics_start"] = T(first_on(vdb, vthr, ge + 0.3, gr - 0.3))
                row["lyrics_end"] = T(last_on(vdb, vthr, ge + 0.3, gr - 0.3))
            row["skip"] = skip_for(dict(row, narration_end=T(ge), narration_resume=T(gr)))
            if row["skip"]:   # proof: none of the narration either side is heard inside the skip
                near = set(TOK(L[b][1])[-8:] if b is not None else []) | set(TOK(L[a_][1])[:8] if a_ is not None else [])
                inside = [w["word"].strip() for w in W if row["skip"][0] < t0 + w["start"] < row["skip"][1] and (TOK(w["word"]) or [""])[0] in near and len(TOK(w["word"])[0]) > 3]
                row["skip_check"] = inside
            res.append(row)
        json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(name, len(res), "blocks", sum(1 for x in res if x["skip"]), "skippable", flush=True)
    print("ALL DONE")

if __name__ == "__main__":
    assert skip_for({"narration_end": 10, "music_start": 11, "music_end": 60, "narration_resume": 62}) == [12.0, 58.5]
    assert skip_for({"narration_end": 10, "music_start": None, "music_end": None, "narration_resume": 14}) is None
    main(sys.argv[1])
