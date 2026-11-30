"""Every spoken and sung word of each episode with its exact time, for tight script timing (first word / last word of
each paragraph). The voice is separated from the music first (Demucs), then transcribed with word timings (whisper).
-> research/words/<name>.json: [[start, end, word], ...] seconds.  make_scripts.py matches the scripts to these.
usage: python research/align_words.py <folder with the episode mp3s> [names...]   (resumable; one file per episode)"""
import glob, json, os, subprocess, sys
import numpy as np
from music_timings import audio_for, HERE


def main(folder, only):
    import torch, torchaudio, whisper
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    sep = get_model("htdemucs").eval(); VOC = sep.sources.index("vocals")
    model = whisper.load_model("medium.en", device="cuda")
    outdir = os.path.join(HERE, "words"); os.makedirs(outdir, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(HERE, "fixed", "*.txt"))):
        name = os.path.basename(f)[:-4]; out = os.path.join(outdir, name + ".json")
        if os.path.exists(out) or (only and name not in only): continue
        mp3 = audio_for(folder, name)
        if not mp3: print(name, "no audio", flush=True); continue
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-i", mp3, "-ac", "2", "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout
        mix = torch.from_numpy(np.frombuffer(raw, np.float32).copy().reshape(-1, 2).T)
        with torch.no_grad(): voc = apply_model(sep, mix[None], device="cuda", split=True, overlap=0.25, progress=False)[0][VOC].mean(0)
        v16 = torchaudio.functional.resample(voc, 44100, 16000).numpy().astype(np.float32)
        r = model.transcribe(v16, fp16=True, language="en", word_timestamps=True, condition_on_previous_text=False)
        W = [[round(w["start"], 2), round(w["end"], 2), w["word"].strip()] for s in r["segments"] for w in s.get("words", [])]
        json.dump(W, open(out, "w", encoding="utf-8"), ensure_ascii=False)
        print(name, len(W), "words", flush=True)
    print("ALL DONE")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
