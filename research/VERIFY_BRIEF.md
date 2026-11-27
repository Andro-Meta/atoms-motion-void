# Brief: final accuracy pass on the AMV wiki pages

You are reviewing pages in `D:\Tools\BraviaDebloat\amv-app\research\wiki2\pages\` written by several agents at
different times. Read `research\WIKI_BRIEF.md` (the page rules) first. Edit pages in place.

## For each page in your list
1. **Facts.** Check every factual claim and every cited timestamp against the proofread transcripts in
   `research\fixed\` (grep the names; read the passage). Fix anything wrong. If a claim can't be found in a transcript,
   in `research\sites.md` / `music.json`, or on Sean's sites, soften it to an inference ("it seems…") or remove it.
2. **Stale statements.** ALL 72 shows are now transcribed and proofread. Remove or fix anything that says an
   episode "has no transcript", "isn't transcribed yet", "pending", "blurb only", etc., and fill in what's now known
   (read the episode's summary in `research\summaries\` and its transcript).
3. **Settled facts every page must agree with:**
   - The First Account is AMV 1–24; Sean: "at about Episode 3 or 4 … it becomes one big story" (radioghost.com/?page_id=58).
     The main line runs AMV 4 → 6 → 12 → 13–24.
   - Fingerprints of the Fallen Down: Part One = AMV 48 (released Jan 2015), Part Two = AMV 49; the 2020 special
     "#1: Montminny" is a later story sharing the name; no Part Three.
   - Night Stories = AMV 50–54 (Sean names 50–51 "Night Stories"; the episodes number chapters through Five in 54).
   - The Stalwarts series = AMV 40–45, made for paying subscribers in 2011, posts dated Nov 2013, re-announced 2018.
   - AMV 38 (The Orwell Storyteller, Part 3) and 39 (untitled stand-alone) were written in 2009 and never produced.
   - "The Girl in the Sack Cloth": posted 2009 for a never-made Nestor Carroway episode; sung in Whisper, Pray, Make Room
     (2012, 45:26); closing song of AMV 51 (19:26).
   - The boy in AMV 43–45 is Sherwin himself at five (57 Washington Street).
   - Sherwin's birth year is inconsistent in the show (≈1937 main line; ≈1929 from AMV 34; mid-1920s from the Lemon
     years). Pages state the contradiction; none picks one as fact.
   - The number sequence in AMV 42 (4, 8, 15, 16, 23, 42) matches the TV series *Lost*: say only that it matches;
     never claim intent ("deliberate nod" etc.).
4. **Spoilers.** The `summary:` line and the opening paragraph must be spoiler-free. Twists, identities, deaths,
   endings and late-story reveals must be inside `||…||` or a `:::spoiler` block. Check that every `:::spoiler` has its
   closing `:::` and every `||` pairs up.
5. **Quotes.** At most ~8 direct quotes per page, each under 15 words, each cited. Paraphrase the rest.
6. **Links.** Every `[[…]]` should point to an existing page id (list the folder) or an episode (`[[AMV 14]]`,
   `[[amv_thebellwetherdispatch3|…]]`). Fix near-misses to the existing id. Add links where a name with its own page is
   mentioned unlinked (first mention per section). Keep front-matter `related:` and `episodes:` accurate.
7. **Style.** Plain, vivid encyclopedic prose; no mention of whisper/transcription/"the transcript says" — cite as
   ([[AMV 18]] 08:26). No meta notes like "this page was written before…".

Don't rename or delete pages, don't change ids. Keep helper scripts in your own new scratchpad subfolder.
Reply with: pages checked, the substantive corrections made (one line each), and any page you think should be merged
or split.
