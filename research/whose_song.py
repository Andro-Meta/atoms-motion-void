"""Which sung songs are Sherwin's own (sleep plan, step 2): match the singing voice with Sean's speaking voice.
A voiceprint (SpeechBrain ECAPA speaker embedding) is taken from narration in several episodes. Each sung stretch from
research/music2 is separated (Demucs vocals) and embedded; its cosine similarity to the voiceprint decides.
The threshold is checked against the songs whose singer the script already names. -> research/whose_song.json
usage: python research/whose_song.py <folder with the episode mp3s>"""
import glob, json, os, re, subprocess, sys
import numpy as np
from music_timings import audio_for, HERE

SHERWIN = re.compile(r"^(sherwin|sleeves)", re.I)
NARRATION = ["AMV12", "AMV22", "amv_30", "amv_45", "amv_oldnumber8", "amv_53"]   # episodes Sherwin narrates at length

def plain_spans(blocks, n=2, size=30):
    """Up to n stretches of `size` s with no music block near them (Sherwin talking alone)."""
    busy = sorted((min(x for x in (b["narration_end"], b["music_start"], b["script_times"][0]) if x is not None) - 5,
                   max(x for x in (b["narration_resume"], b["music_end"], b["script_times"][1]) if x is not None) + 5)
                  for b in blocks if b["script_times"][1] is not None)
    spans, t = [], 60.0
    for a, z in busy + [(1e9, 1e9)]:
        while len(spans) < n and a - t >= size: spans.append((t, t + size)); t += size + 60
        t = max(t, z)
    return spans

def main(folder):
    import torch, torchaudio
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    from speechbrain.pretrained import EncoderClassifier   # speechbrain 0.5 (works with torch 2.1)
    sep = get_model("htdemucs").cuda().eval(); VOC = sep.sources.index("vocals")
    # model files fetched once into amv-app/.cache/spkrec-ecapa-src (huggingface_hub.hf_hub_download, speechbrain/spkrec-ecapa-voxceleb);
    # loaded from that folder because speechbrain 0.5's own downloader no longer works with current huggingface_hub
    src = os.path.join(HERE, "..", ".cache", "spkrec-ecapa-src")
    enc = EncoderClassifier.from_hparams(src, run_opts={"device": "cuda"}, savedir=src,
                                         overrides={"pretrained_path": src.replace("\\", "/")})   # its yaml points at the hub
    def vocals(mp3, a, b):
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(a), "-t", str(b - a), "-i", mp3, "-ac", "2",
                              "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout
        mix = torch.from_numpy(np.frombuffer(raw, np.float32).copy().reshape(-1, 2).T)
        with torch.no_grad(): v = apply_model(sep, mix[None].cuda(), split=True, overlap=0.25, progress=False)[0][VOC].mean(0)
        return torchaudio.functional.resample(v.cpu(), 44100, 16000)
    def embed(x):
        with torch.no_grad(): e = enc.encode_batch(x[None].cuda())[0, 0].cpu().numpy()
        return e / np.linalg.norm(e)
    prints = [embed(vocals(audio_for(folder, n), a, b)) for n in NARRATION
              for a, b in plain_spans(json.load(open(os.path.join(HERE, "music2", n + ".json"), encoding="utf-8")))]
    voice = np.mean(prints, 0); voice /= np.linalg.norm(voice)
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, "music2", "*.json"))):
        name = os.path.basename(f)[:-5]; mp3 = audio_for(folder, name)
        for i, b in enumerate(json.load(open(f, encoding="utf-8"))):
            if not b["sung"] or b["lyrics_start"] is None or b["lyrics_end"] is None: continue
            a, z = b["lyrics_start"], min(b["lyrics_end"], b["lyrics_start"] + 60)
            if z - a < 4: continue
            sim = float(embed(vocals(mp3, a, z)) @ voice)
            out.append({"ep": name, "block": i, "label": b["label"], "sim": round(sim, 3),
                        "known": None if (b["label"] or "").lower() in ("", "music", "unclear", "guitar solo") else bool(SHERWIN.match(b["label"]))})
            print(name, i, b["label"], round(sim, 3), flush=True)
    known = [o for o in out if o["known"] is not None]
    yes = sorted(o["sim"] for o in known if o["known"]); no = sorted(o["sim"] for o in known if not o["known"])
    thr = (min(yes) + max(no)) / 2 if yes and no and min(yes) > max(no) else None
    for o in out: o["sherwin"] = None if thr is None else o["sim"] >= thr
    json.dump({"threshold": thr, "sherwin_known": yes, "others_known": no, "songs": out},
              open(os.path.join(HERE, "whose_song.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Sherwin's labelled songs:", yes, "\nother artists:", no, "\nthreshold:", thr)

if __name__ == "__main__":
    assert SHERWIN.match("Sleeves, \"Lullaby for Liechtenstein\"") and not SHERWIN.match("Edith Piaf, \"Hymn to Love\"")
    B = [{"narration_end": 100, "music_start": 101, "narration_resume": 160, "music_end": 159, "script_times": [95, 160]}]
    assert plain_spans(B) == [(60.0, 90.0), (165, 195)] and plain_spans([]) == [(60.0, 90.0), (150.0, 180.0)]
    main(sys.argv[1])
