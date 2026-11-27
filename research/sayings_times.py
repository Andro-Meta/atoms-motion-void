"""Sherwin-isms: move each play link from the start of the transcript line to the moment the phrase is heard.
A 25 s window from the line's start is transcribed with word times; the first word matching the phrase's key word
(letter-level fuzzy, so "stamp ologist" still matches) sets the time, 1 s early. Not heard: the line start stays.
-> research/sayings_times.json {"ep|t": new t}, which explore_data.py applies.   usage: python research/sayings_times.py <mp3 folder>"""
import difflib, json, os, re, subprocess, sys
import numpy as np
from music_timings import audio_for, HERE
N = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())

def main(folder):
    import whisper
    m = whisper.load_model("medium.en", device="cuda")
    s = open(os.path.join(HERE, "wiki", "explore.js"), encoding="utf-8").read(); X = json.loads(s[s.index("=") + 1:].strip().rstrip(";"))
    out_p = os.path.join(HERE, "sayings_times.json"); out = json.load(open(out_p)) if os.path.exists(out_p) else {}
    for y in X["sayings"]:
        if not y["literal"]: continue
        key = N(max(y["name"].split(), key=len))   # the phrase's most distinctive word
        for ep, t in y["said"]:
            k = "%s|%s" % (ep, t)
            if k in out: continue
            f = ep[4:]; mp3 = audio_for(folder, "AMV%02d" % int(f) if f.isdigit() else "amv_" + f) or audio_for(folder, "amv_" + f)
            raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "quiet", "-ss", str(t), "-t", "25", "-i", mp3, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
            r = m.transcribe(np.frombuffer(raw, np.float32).copy(), fp16=True, language="en", word_timestamps=True, condition_on_previous_text=False, temperature=0.0)
            W = [(N(w["word"]), w["start"]) for sg in r["segments"] for w in sg["words"]]
            hit = None
            for i in range(len(W)):   # one word, or two joined ("stamp ologist")
                for txt in (W[i][0], W[i][0] + (W[i + 1][0] if i + 1 < len(W) else "")):
                    if txt and difflib.SequenceMatcher(None, txt[:len(key) + 2], key).ratio() >= 0.8: hit = W[i][1]; break
                if hit is not None: break
            out[k] = round(t + max(0, hit - 1.0)) if hit is not None else t
            print(y["name"][:30], ep, t, "->", out[k], flush=True)
            json.dump(out, open(out_p, "w"))
    print("ALL DONE", len(out))

if __name__ == "__main__":
    main(sys.argv[1])
