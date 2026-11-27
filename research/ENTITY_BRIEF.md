# Brief: list every named thing in the AMV transcripts

Goal: a complete index of everything with a name in Sean Hurley's *Atoms, Motion & the Void*, so the fan wiki can
cover all of it. Sources: `D:\Tools\BraviaDebloat\amv-app\research\fixed\<file>` (proofread transcripts, `[mm:ss]`
lines, `♪` = song lyric). Canonical spellings: `research\names.json`.

For each file you are given, read the whole transcript and write `research\entities\<file name without .txt>.json`:

```json
[
 {"name": "Errol McCluskey", "type": "character", "aka": ["Errol", "the Exponent of Westbrook"],
  "times": ["17:50", "18:30"], "note": "Sherwin's predecessor at Westbrook; a woman, to his surprise"}
]
```

- `type`: character | place | thing (named object, vehicle, building, device, food brand…) | organisation | work
  (book, play, film, radio show, song, painting mentioned *in the story*) | event (festival, war, storm…) |
  real-person (a real figure referenced: Eddie Cantor, Orwell…) | concept (an invented term or idea: "Thirteenification
  of Corners", "cladistics" only if the show gives it special meaning).
- Include minor ones: every named person, animal, street, shop, town, ship, book. Unnamed but important recurring
  figures too ("the old woman in the sack cloth", "the Stalwart in the grey coat") with a descriptive name.
- Skip: the music credits read at the start/end of episodes, the sponsor/website plugs, and song lyrics.
- `times`: up to 5 timestamps where it appears (first one first). `note`: one factual line from this episode (no
  speculation). Merge variants of the same name in one entry (`aka`).

Write valid JSON (check with `python -c "import json;json.load(open(r'...',encoding='utf-8'))"`). Don't edit any other
file. Reply with one line per file: entity count.
