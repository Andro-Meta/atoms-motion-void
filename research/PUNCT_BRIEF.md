# Brief: restore sentence punctuation in proofread AMV transcripts

In some stretches of `D:\Tools\BraviaDebloat\amv-app\research\fixed\*.txt` the speech-to-text dropped every full stop
and capital letter, so a minute or more of narration reads as one run-on. Restore it.

## Do
- In each file you're given, find the stretches where lines have no `.`, `!` or `?` (the "from" timestamps below are
  the longest ones, but fix every such stretch in the file).
- Add sentence punctuation (`.` `,` `?` `!` `;` `:` `—` and quotation marks for dialogue) and capitalise sentence starts,
  names and "I". Write the narration the way it would appear in a well-edited book.
- A sentence may run across several `[mm:ss]` lines: put the full stop where the sentence ends, which may be mid-line.

## Never
- Never add, remove, reorder or change a single word (not even "gonna" -> "going to", not even a misheard word).
  Hyphens, apostrophes and capitals are fine; letters are not. A script compares every file word-for-word afterwards
  and rejects the whole file if any word changed.
- Never change, add, delete, join or split `[mm:ss]` lines, and never touch the first two lines or lines starting
  with `♪`.

Edit the files in place (`research\fixed\`). Backups are in `research\fixed_prepunct\`; when done, run
`python D:\Tools\BraviaDebloat\amv-app\research\punct_check.py` — every one of your files must print `OK`. If one prints
`BAD`, copy it back from `fixed_prepunct\` and redo it. Keep helper scripts in your own new scratchpad subfolder.
Reply with your files and the check output.
