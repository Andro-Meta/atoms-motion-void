# Brief: merge the re-listened passages into the proofread AMV transcripts

`D:\Tools\BraviaDebloat\amv-app\research\fixed\<name>.txt` are the proofread transcripts (`[mm:ss] text`; `♪` = song).
For the hard spots in them, the audio was transcribed again with a stronger model (whisper large-v3). The results are in
`research\relisten\<name>.json`, a list of entries:
`{kind, start, end, line, old, prev, next, heard: [{start, end, text, no_speech}]}` — `start`/`end` in seconds,
`old` = the transcript line at that spot, `prev`/`next` = its neighbours, `heard` = what large-v3 heard in that clip
(clip = a few seconds around the spot), `no_speech` = the model's probability that there was no speech.

## kind = "unclear"
`old` contains `[unclear]`. Find, in `heard`, the words that sit where `[unclear]` is (align by the words around it).
Replace `[unclear]` with them **only** if they are clearly the right words: they fit the sound-alike original, the
grammar and the sense. Use canonical spellings from `research\names.json`. Otherwise leave `[unclear]`.
Change nothing else in that line.

## kind = "gap"
A silent stretch between `old` (at `start`) and the next line (just before `end`). Read `heard`:
- **Narration or dialogue the first pass skipped** → insert it as new lines `[mm:ss] text`, timestamp = the segment's
  `start` (mm:ss, rounded down), in time order between the two existing lines. Proofread it like the rest (names,
  punctuation, capitals).
- **Song lyrics** → insert as `♪ ` lines the same way (no song names unless the blurb's "Music by" list makes it certain).
- **Skip**: hallucinations — "Thank you", "Thanks for watching", "Subtitles by…", a phrase repeated over and over, text
  that just repeats a neighbouring line, gibberish, segments with `no_speech` ≥ 0.6 — and anything already in the
  transcript just before or after the gap.

## Rules
- Never change, delete, reorder or re-time any existing line, except replacing `[unclear]` as above.
- Don't touch the first two lines.
- Edit `research\fixed\<name>.txt` in place, keeping its line endings. A backup is in `research\fixed_prerelisten\`.
- When done, run `python D:\Tools\BraviaDebloat\amv-app\research\relisten_check.py`. It must print `all OK` for your
  files (it checks every file; ignore BAD lines for files that aren't yours only if another agent is mid-way). If one of
  yours is BAD, restore it from the backup and redo it.
- Keep helper scripts in your own new scratchpad subfolder.

Reply with, per file: how many `[unclear]` you filled (and how many you left), how many lines you added in gaps (narration
vs song), and anything notable (a recovered passage that matters to the story).
