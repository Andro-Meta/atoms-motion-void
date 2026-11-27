# Brief: fill the remaining [unclear] spots from the vocal-isolated re-listen

`D:\Tools\BraviaDebloat\amv-app\research\fixed\<name>.txt` are the proofread transcripts. Each remaining `[unclear]` was
transcribed again: ~30 s of audio around it, the music removed (Demucs vocal isolation), whisper large-v3 with careful
decoding. Results: `research\relisten2\<name>.json`, entries
`{line, time, text, prev, next, candidates, heard}` — `text` = the line with `[unclear]`, `candidates` = for each
`[unclear]` in the line (in order), the heard words that sit between the known words on either side (null/"" if the
aligner couldn't place them), `heard` = the full re-heard text of the ~30 s window (it overlaps the neighbouring lines).

## For each [unclear]
1. Read `prev`, `text`, `next` and the `heard` passage. Find in `heard` the stretch that corresponds to the line; the
   words that fill the `[unclear]` are the ones between the known words. `candidates` is a hint, not an answer.
2. Replace `[unclear]` with those words when they make sense in context and fit the sound of what's around them.
   Use canonical spellings (`research\names.json`). Proofread them (punctuation/capitals) like the rest.
3. Whole-line `[unclear]` (e.g. a crow count `[unclear]!`): rebuild the line from the `heard` passage when the pattern
   is clear (e.g. AMV 31's crow count goes "You see a crow of one! Two! Crow of two! Three! …").
4. If `heard` is itself garbled or doesn't cover the spot, leave `[unclear]`. Never invent words.

## Rules
- Change only the `[unclear]` parts of lines that contain `[unclear]`. Every other word and every other line stays
  exactly as it is; never add, delete, reorder or re-time lines. Keep line endings.
- Baseline backup: `research\fixed_prerelisten2\`. When done run
  `python D:\Tools\BraviaDebloat\amv-app\research\relisten_check.py fixed_prerelisten2` — it must print `all OK`
  (ignore other agents' files if they are mid-way). If one of yours is BAD, restore it from the backup and redo it.
- Keep helper scripts in your own new scratchpad subfolder.

Reply: per file, filled / left, and every line you changed shown as `time: before -> after`.
