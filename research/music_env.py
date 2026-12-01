"""The music on its own, for the song marker: each show's accompaniment (Demucs: everything but the voice), as a peak
level per 2 ms on a dB scale (0-255), so songs show up clearly even under Sherwin's voice.
-> research/songs/env/<show>.music.bin   (resumable)
usage: python research/music_env.py <folder with the episode mp3s> [shows...]"""
import os, subprocess, sys
import numpy as np
from music_timings import audio_for, HERE

BIN = 0.002


def main(folder, only):
    import torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    sep = get_model("htdemucs").eval(); VOC = sep.sources.index("vocals")
    out = os.path.join(HERE, "songs", "env"); os.makedirs(out, exist_ok=True)
    names = [f[:-4] for f in sorted(os.listdir(os.path.join(HERE, "fixed"))) if f.endswith(".txt")]
    for t in names:
        p = os.path.join(out, t + ".music.bin"); mp3 = audio_for(folder, t)
        if os.path.exists(p) or not mp3 or (only and t not in only): continue
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-i", mp3, "-ac", "2", "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout
        mix = torch.from_numpy(np.frombuffer(raw, np.float32).copy().reshape(-1, 2).T)
        with torch.no_grad(): src = apply_model(sep, mix[None], device="cuda", split=True, overlap=0.25, progress=False)[0]
        acc = (src.sum(0) - src[VOC]).mean(0).numpy()
        n = int(44100 * BIN); k = len(acc) // n
        pk = np.abs(acc[:k * n]).reshape(k, n).max(1)
        db = 20 * np.log10(pk + 1e-6)
        open(p + ".tmp", "wb").write(np.clip((db + 60) / 60 * 255, 0, 255).astype(np.uint8).tobytes()); os.replace(p + ".tmp", p)
        print(t, k, "bins", flush=True)
    print("ALL DONE")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
