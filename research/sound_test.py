"""Test the Sound feature against the real audio (sleep plan, step 5).
  loud:  each episode decoded, run through the app's exact volume rules (PlayerService.follow, 200 ms steps), and
         measured with EBU R128 momentary loudness (400 ms windows, every 100 ms). Music peaks are compared with the
         voice's own loud moments (95th percentile of momentary loudness outside music), before and after.
  skips: around both edges of every skip the voice is separated (Demucs) and transcribed with word times (Whisper).
         A skip fails if a word of the narration line before it is heard after the jump-off point, or a word of the
         line after it is heard before the landing point (i.e. part of a spoken line would be skipped).
usage: python research/sound_test.py <folder with the episode mp3s> loud|skips"""
import glob, json, os, re, subprocess, sys
import numpy as np
from music_timings import lines, blocks, audio_for, TOK, HERE
from make_sound import app_id

SR = 48000

def envelope_db(n_steps, gain, music):
    """Gain in dB at each 200 ms step: same smoothing as the app (base cut via volume, boost via LoudnessEnhancer)."""
    base = 10 ** (min(0, gain) / 20); boost = max(0, gain); vol = base; out = np.zeros(n_steps)
    for k in range(n_steps):
        t = k / 5; target = base
        for a, z, f, to, sung, his, down in music:
            if a - 2 <= t < z: target = base * 10 ** (-down / 20)
        vol += (target - vol) * (0.35 if target < vol else 0.15)
        out[k] = 20 * np.log10(max(vol, 1e-5)) + boost
    return out

def momentary(x):
    """EBU R128 momentary loudness every 100 ms for a mono float32 signal at SR."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", "ebur128=framelog=info", "-f", "null", "-"], input=x.astype(np.float32).tobytes(),
                       capture_output=True).stderr.decode("utf-8", "replace")
    return np.array([float(m) if m != "-inf" else -70.0 for m in re.findall(r"\sM:\s*(-?[\d.]+|-inf)", r)])

def loud(folder):
    S = json.load(open(os.path.join(HERE, "..", "assets", "sound.json"), encoding="utf-8"))
    res = []
    for f in sorted(glob.glob(os.path.join(HERE, "music2", "*.json"))):
        name = os.path.basename(f)[:-5]; s = S.get(app_id(name))
        if not s: continue
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-i", audio_for(folder, name), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, np.float32)
        env = envelope_db(len(x) // (SR // 5) + 1, s["g"], s["m"])
        g = 10 ** (np.repeat(env, SR // 5)[:len(x)] / 20)
        y = x * g
        clipped = float((np.abs(y) > 1.0).mean() * 100)      # the phone's enhancer limits these; reported, not hidden
        mb, ma = momentary(x), momentary(np.clip(y, -1, 1))
        mb, ma = mb[:min(len(mb), len(ma))], ma[:min(len(mb), len(ma))]   # the meter can emit a frame or two more on one side
        t = np.arange(len(mb)) / 10
        music = np.zeros(len(mb), bool)
        for a, z, *_ in s["m"]: music[(t >= a - 2) & (t < z + 2)] = True
        vb, va = np.percentile(mb[~music & (mb > -60)], 95), np.percentile(ma[~music & (ma > -60)], 95)
        for a, z, *_ in s["m"]:
            w = (t >= a) & (t < z)
            if w.sum() < 5: continue
            res.append({"ep": name, "a": a, "before": round(float(mb[w].max() - vb), 1), "after": round(float(ma[w].max() - va), 1)})
        print(name, "voice(95%%) %.1f -> %.1f LUFS, clipped %.3f%%" % (vb, va, clipped), flush=True)
        res.append({"ep": name, "voice_before": round(float(vb), 1), "voice_after": round(float(va), 1), "clipped_pct": round(clipped, 3)})
    json.dump(res, open(os.path.join(HERE, "sound_test_loud.json"), "w"), indent=0)
    st = [r for r in res if "a" in r]; v = [r for r in res if "voice_after" in r]
    for lim in (3, 6, 9):
        print("music momentary peak > voice +%d LU: before %d, after %d (of %d)" % (lim, sum(r["before"] > lim for r in st), sum(r["after"] > lim for r in st), len(st)))
    va = [r["voice_after"] for r in v]; vb = [r["voice_before"] for r in v]
    print("voice (95%% momentary) spread: before %.1f LU, after %.1f LU" % (max(vb) - min(vb), max(va) - min(va)))
    print("worst after:", sorted(((r["after"], r["ep"], r["a"]) for r in st), reverse=True)[:10])
    print("most clipping:", sorted(((r["clipped_pct"], r["ep"]) for r in v), reverse=True)[:5])

def skips(folder):
    import torch, torchaudio, whisper
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    sep = get_model("htdemucs").cuda().eval(); VOC = sep.sources.index("vocals")
    model = whisper.load_model("medium.en", device="cuda")
    S = json.load(open(os.path.join(HERE, "..", "assets", "sound.json"), encoding="utf-8"))
    def heard(mp3, a, b):
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(max(0, a)), "-t", str(b - max(0, a)), "-i", mp3, "-ac", "2", "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout
        mix = torch.from_numpy(np.frombuffer(raw, np.float32).copy().reshape(-1, 2).T)
        if mix.shape[1] < 44100: return []
        with torch.no_grad(): v = apply_model(sep, mix[None].cuda(), split=True, overlap=0.25, progress=False)[0][VOC].mean(0)
        v16 = torchaudio.functional.resample(v.cpu(), 44100, 16000).numpy().astype(np.float32)
        r = model.transcribe(v16, fp16=True, language="en", word_timestamps=True, condition_on_previous_text=False)
        return [((TOK(w["word"]) or [""])[0], max(0, a) + w["start"], max(0, a) + w["end"]) for s_ in r["segments"] for w in s_.get("words", [])]
    out, bad = [], []
    for f in sorted(glob.glob(os.path.join(HERE, "music2", "*.json"))):
        name = os.path.basename(f)[:-5]; s = S.get(app_id(name)); mp3 = audio_for(folder, name)
        L = lines(os.path.join(HERE, "fixed", name + ".txt")); B = blocks(L)
        for st in s["m"]:
            a, z, f0, f1 = st[:4]
            if f0 < 0: continue
            k = next((i for i, (b, a_, lyr) in enumerate(B) if (L[b][0] if b is not None else 0) <= f0 and (a_ is None or L[a_][0] >= f1)), None)
            b, a_, _ = B[k] if k is not None else (None, None, None)
            before = set(TOK(L[b][1])[-6:]) if b is not None else set()
            after = set(TOK(L[a_][1])[:6]) if a_ is not None else set()
            w0 = heard(mp3, f0 - 6, f0 + 4); w1 = heard(mp3, f1 - 4, f1 + 6)
            cut_before = [w for w, s0, e0 in w0 if w in before and len(w) > 2 and e0 > f0 + 0.2]     # line before runs past jump-off
            cut_after = [w for w, s0, e0 in w1 if w in after and len(w) > 2 and s0 < f1 - 0.2]       # line after starts before landing
            row = {"ep": name, "from": f0, "to": f1, "cut_before": cut_before, "cut_after": cut_after,
                   "landing_words": [w for w, s0, e0 in w1 if s0 >= f1][:6]}
            out.append(row)
            if cut_before or cut_after: bad.append(row)
            print(name, f0, f1, "OK" if not (cut_before or cut_after) else "CUT %s %s" % (cut_before, cut_after), flush=True)
    json.dump(out, open(os.path.join(HERE, "sound_test_skips.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("skips tested: %d, cutting into a spoken line: %d" % (len(out), len(bad)))

if __name__ == "__main__":
    e = envelope_db(20, -6.0, [[3, 5, -1, -1, 1, 0, 10.0]])   # ducking starts at t=1 (2 s early)
    assert abs(e[0] + 6) < 0.5 and e[12] < -12
    {"loud": loud, "skips": skips}[sys.argv[2]](sys.argv[1])
