# Brief: final review of the AMV transcripts (errors, gaps, formatting)

The files in `D:\Tools\BraviaDebloat\amv-app\research\fixed\*.txt` are proofread speech-to-text transcripts of Sean
Hurley's podcast *Atoms, Motion & the Void* (narrator Sherwin Sleeves). They become the read-along scripts in the app
(`make_scripts.py` joins lines into paragraphs) and the source of a fan wiki. This is the last pass: they should read
like a well-edited book of exactly what is said.

Format: line 1 title, line 2 blurb, line 3 blank (never touch these), then one `[mm:ss] text` line per stretch of
speech. `♪ ` starts a song lyric line. `[unclear]` marks words nobody could make out.

Edit your files **in place** in `research\fixed\`. The untouched copies are in `research\fixed_preholes\`.

## 1. Fill gaps where speech was skipped
`research\holes\<same name>.json` lists stretches where the transcript has far less text than the time allows. Each
entry: `time` / `next_time` (the two lines around the gap), `text` / `next` (those lines), `vocal_share` (how much of
the sound is voice; low = mostly music), `heard` and `segments` (a fresh, careful re-listen of the window, music
removed, with times), `between` (the heard words that fall between `text` and `next`, if they could be lined up).
- If the re-listen contains narration that's missing from the transcript, add it: a new `[mm:ss]` line (time from
  `segments`, which must fall between the two lines' times) or appended to the line before.
- If the re-listen shows the existing words around the gap were wrong (e.g. the transcript has `The` / `seeing
  feeling reverberated` and the re-listen has `A spacious, emptying feeling reverberated`), correct them.
- Ignore: "Thank you." / "Thanks for watching" / subtitle credits / names of transcribers (hallucinations on music),
  silence, and music. Song lyrics may be added as `♪ ` lines only when clearly sung words, not guesses.
- Use judgment: the re-listen is good but not perfect. Prefer it where it makes sense in context and the old text
  doesn't.

## 2. Fix remaining errors (read every line)
- **Mis-hearings**: a word that makes no sense where a sound-alike obviously does. Only change when you're
  confident from sound plus context; otherwise leave it. Sherwin's prose is deliberately odd and ornate — never "fix" style, rare words, invented words or odd metaphors.
- **Names**: canonical spellings in `research\names.json`.
- **Garbled grammar** from the recogniser (dropped/doubled words, "and of a sudden" for "all of a sudden",
  split words) where the intended words are obvious.
- **Punctuation and capitals**: full stops, commas, question marks, `—` for breaks, capitals for sentence starts and
  names. Some stretches (especially the Old Numbers, `amv_oldnumber7/8/...`, which are chatty live talk) have no
  sentence punctuation at all: punctuate them like a clean interview transcript ("Um", "uh" may stay).
- **Titles of works** (books, plays, films, songs, radio shows) in their normal capitalisation; no italics markup.
- `[unclear]`: replace only if context now makes the word certain (e.g. the same phrase recurs elsewhere). Never invent.

## 3. Formatting
- **Dialogue in quotation marks.** Put straight double quotes `"` around every spoken line — characters' speech and
  Sherwin's own reported speech: `"Welcome to Westbrook, Sherwin," said McCluskey.` `Skate? I said.` ->
  `"Skate?" I said.` Quotes may open on one `[mm:ss]` line and close on a later one. Use single quotes for a quote
  inside a quote. Don't quote indirect speech ("she said that she…") or Sherwin's narration to the listener.
- Postcards, letters, signs, notes read aloud: quote them too if short; long read-out letters can stay unquoted.
- The radio-play / film / news clips that open many episodes: leave as plain lines.
- Keep `♪` lyric lines as they are (don't punctuate or "correct" lyrics beyond names).

## Rules
- Never paraphrase, modernise, summarise or reorder. Every change must be either a correction of what was said or
  punctuation/formatting.
- Keep every existing `[mm:ss]` line and its time (you may change its text). You may add lines (gap fills); you may
  delete a line only if it is pure recogniser junk ("Thank you." on music, a repeated loop).
- Keep helper scripts in your own new subfolder of
  `C:\Users\Owner\AppData\Local\Temp\claude\7f03b630f220a78e\514a0697-03d0-409b-810f-e42cfcd58cc6\scratchpad\review\`.
- When done, run `python D:\Tools\BraviaDebloat\amv-app\research\review_check.py <your files>` and read its list of
  word changes for each file: every one must be a correction you mean (it ignores punctuation). Any `BAD` line must
  be fixed (a dropped timestamp is BAD unless it was junk you deleted — say so).

Reply (under 200 words) with, per file: gaps filled, word edits (from review_check), dialogue quoting done (yes/no),
and anything you were unsure of with its time.
