# Brief: fact-check list 4 of the AMV wiki against the scripts

Pages for the *Atoms, Motion & the Void* fan wiki (`research\wiki2\pages\<id>.md`). Check each page on your list
against the proofread transcripts and fix it in place. Page rules: `research\WIKI_BRIEF.md` (read it first).
Transcripts: `research\fixed\` (AMV 9–24 are `AMV09.txt`…; others `amv_<n>.txt` or the special's name, e.g.
`amv_thestarlightexpress.txt`). Episode write-ups: `research\summaries\`. Real-world facts: `research\about.md`,
`research\sites.md`. Canonical spellings: `research\names.json`.

## For each page
- Open every cited passage (`[[AMV n]] mm:ss`, or a special's link and time) and confirm the claim is said there
  (within ~30 s). Fix the claim, quote or time, or delete it if nothing supports it. Uncited claims: find support
  (and add the citation) or soften to a labelled inference ("probably", "it seems") or delete.
- A bare time after a citation reads as the same episode: make sure it is, or cite the right one.
- Quotes: exact, and under 15 words. Longer ones: trim or paraphrase.
- `episodes:` front-matter and any Appearances list: only episodes where the subject really appears or is named.
- Twists, deaths, identities and endings inside spoilers; the opening paragraph and `summary` spoiler-free.
- Every `[[link]]` must point at an existing page in `research\wiki2\pages\` or at an episode. Fix or unlink.

## Do NOT get these wrong (a previous checker did)
- **Lost episodes are real.** AMV 38, AMV 39, Old Number 5 and Old Number 11 have no transcript because the audio is
  lost, but they DO have entries in the episode guide (`amv-38`, `amv-39`, `amv-oldnumber5`, `amv-oldnumber11`).
  Never unlink `[[AMV 38]]` / `[[AMV 39]]` or the Old Numbers, never remove them from `episodes:`, and never say they
  don't exist. Claims about them come from the blurbs/summaries; leave such claims alone unless a transcript
  contradicts them.
- Don't drop dates or real-world facts that come from `about.md` / `sites.md` (e.g. "written in 2009") just because
  the audio doesn't say them.
- Words in the transcripts that look odd ("Corinsine", "Icelandic Aufia Palisades Theza") are deliberate hearings:
  never "correct" a transcript-matching spelling.

## Hints, not truth
`research\factcheck\list4-partial.patch` holds unreviewed edits from an earlier checker that was stopped part-way
(46 pages, against older text). For your pages you may look at its hunks as leads, but verify each against the
transcript yourself; don't apply it.

## Rules for editing
- Edit only the pages on your list. Keep CRLF line endings (the files use them) and the front-matter format.
- Change only what is wrong; don't rewrite for style.

## Log
Append one line per change to your log file (path in your task), in this form:
`page-id: what was wrong -> what it says now (evidence: file mm:ss)`
Reply in under 150 words: pages checked, number of changes, the worst errors, anything you were unsure about.
