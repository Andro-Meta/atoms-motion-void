# Brief: character review and spoiler tags (steps 1-2 of the plan in the AMV Script Issues tracker)

Suggested model: Haiku 5.5. Start a session in `D:\Tools\BraviaDebloat\amv-app` and say: "Do research\CHARS_BRIEF.md".

## Context
Fan wiki for *Atoms, Motion & the Void* (narrator Sherwin Sleeves), bundled in the Android app. Pages: `research\wiki2\pages\*.md`
(markdown + front matter, ~473 pages), written from the master transcripts `research\fixed\*.txt` (`[mm:ss] text`, ♪ = lyrics;
files AMV01..AMV62 and amv_<special>). Rules: `research\WIKI_BRIEF.md` (format, links, spoilers) and `research\INUNIVERSE_BRIEF.md`
(story world only, no real-world production or author material). The scripts already link 912 names to pages via
`assets\wikilinks.json` ([name, page id] pairs). Goal: every character page rich and accurate; spoilers hidden until the reader
has heard the episode they come from.

## Boundaries
Work only in `research\wiki2\pages\` plus new helper files under `research\` prefixed `chars_`. Do NOT touch `src\`, `assets\`,
`research\wiki\index.html`, `research\music*`, `research\fixed\`, and don't publish. The main session owns the app, the renderer,
publishing, and adds episode-based spoiler unlocking afterwards.
Python: `C:\Users\Owner\AppData\Local\Programs\Python\Python311\python.exe`.

## Step 0 (a script, no reading by the model)
`research\chars_index.py`: with the names in `assets\wikilinks.json` (whole-word, longest first; skip names starting "Sherwin"
and "Sleeves"), scan all `research\fixed\*.txt` -> `research\chars_index.json`: for each `type: character` page id, every line
mentioning it as [episode file, mm:ss, text]. Also list capitalised names recurring in 2+ episodes with no page (skip
sentence-initial common words). Print and save the "before" counts: character pages, pages missing episodes they're mentioned
in, pages under 150 words, unlinked candidates.

## Step 1 (pages)
For each character page, read ONLY its lines from `chars_index.json` (plus a line either side if needed) and enrich it: who
they are, what they want, what happens to them, relationships (`[[links]]`), memorable details or short quotes, every episode
they appear in with minutes. Never invent; every claim cites `[[AMV n]] mm:ss`. Keep each `id`. Create pages for candidates that
are clearly characters with 2+ appearances. Batches of ~20 pages; after each, append a line to `research\chars_progress.md` so
the work can resume.

## Step 2 (spoilers)
Twists, identities, deaths, endings and late-story changes go in spoilers per WIKI_BRIEF, now tagged with the episode they come
from: inline `||{AMV 24} text||`, block `:::spoiler {AMV 24} title`; specials use their file id (`{amv_onefellswoopchapters58}`).
Tag existing spoilers too. Opening paragraph and `summary` stay spoiler-free.

## Done
`research\make_az.py` and `research\wiki.py` run cleanly; every `[[target]]` resolves to a page id, name, aka or episode (0
broken); "after" counts (pages missing episodes, pages under 150 words, untagged spoilers: target 0). Report under 150 words:
before/after counts, pages created, anything unsure.
