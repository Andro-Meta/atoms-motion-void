# Brief: proofread whisper transcripts of "Atoms, Motion & the Void"

The transcripts in `D:\Tools\BraviaDebloat\amv-app\research\transcripts\` are machine (whisper) output of Sean Hurley's
podcast, narrated by Sherwin Sleeves. They become the read-along scripts in the app and the source for a fan wiki,
so they must read as the episode actually sounds, with every name spelled right.

For each file you are given, write a corrected copy to `D:\Tools\BraviaDebloat\amv-app\research\fixed\<same file name>`.
Do not edit the original. Do not edit any other file.

## Keep
- The first two lines (title, blurb) and the blank line exactly as they are.
- Every `[mm:ss]` timestamp, in order. One output line per input line, except where you delete a junk line (below)
  or join a sentence that whisper split mid-word. Never move text to a different timestamp's line by more than one line.

## Fix
1. **Names**: use `D:\Tools\BraviaDebloat\amv-app\research\names.json` (canonical spellings; `uncertain` entries
   say which spelling to prefer) and the episode's own title and blurb. Examples: Sherwin Sleeves (never "Show in
   Sleeves", "Shewan"), the Stalwarts (never "Stolworth"), Artur Barrel-Bain (never "Beryl Bane", "Barrelbane"),
   Atoms, Motion & the Void (never "Adams Motion"), Marked Mountain (never "Market Mountain").
2. **Clear mis-hearings**: a wrong word that sounds like the right one and makes no sense in context ("weaparas" ->
   "weapons"). Only when the right word is obvious from sound plus context.
3. **Punctuation and capitalisation** where whisper garbled it (keep Sherwin's long sentences; don't rewrite style).

## Mark
- **Song lyrics / music**: lines that are a song (the opening and closing music, songs mid-episode) start with `♪ `.
  If you can tell which credited song it is (the blurb's "Music by" list), you may add it once at the first line,
  e.g. `♪ [Edith Piaf, "Hymn to Love"] ...`. Don't correct lyrics beyond names; don't add lyrics that aren't there.
- **Unrecoverable words**: replace with `[unclear]`. Never invent words to fill a gap.

## Delete
- Whisper hallucinations: a line that is only "Thank you.", "Thanks for watching", "Subtitles by …", or the same
  short phrase repeated over and over (e.g. 40 lines of "he"). Keep one if it's genuinely spoken.

## Don't
- Don't paraphrase, summarise, modernise or tidy Sherwin's wording. Don't merge many lines into paragraphs (a later
  step does that). Don't add commentary inside the transcript.

When done, reply with one line per file: name, lines in -> lines out, number of fixes, anything you were unsure of
(with timestamp). Add any newly found name spellings to your reply so the name list can be updated.
