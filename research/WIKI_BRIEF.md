# Brief: writing pages for "The Sherwin Sleeves Notebooks" (the AMV fan wiki)

A deep, interconnected fan wiki for Sean Hurley's podcast *Atoms, Motion & the Void* (narrator Sherwin Sleeves).
Think of a well-kept fandom wiki: every character, place, thing, organisation, theme and story has its own page,
pages link to each other constantly, and spoilers are hidden until the reader taps them.

## Sources (all under `D:\Tools\BraviaDebloat\amv-app\research\`)
- `fixed\*.txt` — proofread transcripts (`[mm:ss]` lines; `♪` = song). Use these as the primary source; fall back to
  `transcripts\*.txt` only if no fixed copy exists. **Verify every claim against a transcript and cite the timestamp.**
- `summaries\*.md` — per-episode summaries (good for orientation; check details in the transcript).
- `first-account.md` — the First Account (AMV 1–24) pieced together, with verified threads.
- `sites.md`, `music.json` — facts from Sean's sites (with URLs).
- `names.json` — canonical spellings. Always use them.
- Episode ids: episodes are `amv_<n>` (amv_9), specials use their transcript name without `.txt`
  (amv_thebellwetherdispatch3, amv_thestarlightexpress, …).

## Page file format
Write one Markdown file per page to `D:\Tools\BraviaDebloat\amv-app\research\wiki2\pages\<id>.md`, where `<id>` is
lowercase-hyphenated (`branson`, `the-stalwarts`, `errol-mccluskey`, `westbrook`, `theme-fire`, `story-first-account`).
Check the folder first: if the page exists, improve it rather than replace it.

```
---
id: branson
type: character            # character | place | thing | organisation | theme | story | topic
name: Branson
aka: ["Mr. Branson"]       # other names it goes by (and canonical misspellings readers might search for)
episodes: [amv_4, amv_6, amv_12]     # every show it appears in or is mentioned in (verified by search)
first: amv_4
related: [the-stalwarts, sherwin-sleeves, streamlines-of-the-futurist]
summary: Sherwin's recruiter into the Stalwarts and his paymaster.   # one line, NO spoilers
---
Body in Markdown.
```

## Body
- Open with a spoiler-free paragraph: who/what it is and where it first appears.
- Then `##` sections suited to the type. Character: Appearance & manner, History, In the story (episode by episode),
  Relationships, Quotes, Trivia, Open questions. Place: Description, What happens here, Connections.
  Theme: How it shows up (episode by episode with timestamps), Variations, Related themes.
  Story: Overview, Parts (in story order), Full plot, Timeline, Characters, Loose ends.
- **Links**: write `[[Page Name]]` or `[[page-id|shown text]]` for every mention of anything that has (or should
  have) its own page. Link episodes as `[[AMV 14]]` or `[[amv_thebellwetherdispatch3|Bellwether Dispatch 3]]`.
  Link generously — the first mention in every section at least. It is fine to link to a page nobody has written yet
  if it clearly deserves one (it will be created later).
- **Spoilers**: anything that gives away a twist, an identity, a death, an ending, or what happens late in a story
  goes inside a spoiler. Inline: `||Tristam is one of the Antioch twins||`. Block:
  ```
  :::spoiler The end of AMV 24
  Text…
  :::
  ```
  The opening paragraph and `summary` must never need a spoiler.
- **Citations**: put the episode and timestamp after a claim: `([[AMV 18]] 08:26)`. Quotes under 15 words, a few per
  page at most, always cited.
- **Certainty**: if something is your inference, say so ("probably", "it seems") — never present a guess as fact.
  Contradictions in the show get their own "Contradictions" or "Open questions" bullet.
- Plain, vivid encyclopedic prose. No filler. Depth over length padding: specific details, connections, echoes.

## Don't
- Don't invent events, names or quotes. Don't copy long passages or song lyrics. Don't mention whisper or
  transcription errors on the page (just use the right spelling). Don't edit files other than your pages.

When done, reply with the list of pages written (id, type, one line) and any pages you linked to that don't exist yet.
