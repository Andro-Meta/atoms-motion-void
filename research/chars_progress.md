# CHARS progress (CHARS_BRIEF steps 0-2)

- [x] Step 0: chars_index.py -> chars_index.json. Before counts in chars_before_counts.txt
      (note: that untagged-spoiler figure double-counted closing `||`; fixed in chars_index.py).
- [x] Step 1 (mechanical pass, chars_enrich.py --apply): every character page's `episodes`/`first` now
      lists every episode in chars_index.json; episodes not cited in the body get an `## Appearances`
      list with transcript minutes. Cheops (under 150 words) expanded.
- [x] Step 2: all spoilers tagged {AMV n} / {episode-id} (character pages and all other pages).
      Tag source: explicit citation in spoiler, else line tail citation, else matching transcript minute,
      else latest episode of the page (conservative: hides until the last episode that names it).
- [ ] Narrative enrichment (who they are, wants, quotes, relationships) for the 160 character pages: NOT done
      beyond the above. Pages were already largely written; a per-page read is still open.
- [ ] Candidate pages (156 unlinked capitalised names): none created. Top candidates are mostly
      non-characters (Void, Atoms, Motion, Sherwin, places, weekdays). Needs a hand review.
- [!] make_az.py regenerates a-z-*.md and drops the spoiler tags added by chars_enrich.py --all-spoilers.
      Re-run `chars_enrich.py --apply --all-spoilers` after any make_az.py run.

Checks (after): missing episodes 0; under 150 words 0 (cheops fixed; re-check after any edits); untagged spoilers 0;
broken [[links]] 0 (chars_linkcheck.py); wiki.py --test ok; wiki.py and make_az.py run.
- Batch 1 (10 thinnest): edwin-dooch, commissioner-mcnair, rebecca-ashbery, donald, karen, pumpkin-fox, ted, the-vicar, terry appended; juergen checked, already covered, unchanged. Four spot fixes after self-review (unsourced claims removed).
- Batch 2 (agnes-keller, cheops, fancy-chicken-hobbyists, allnuts, gordons-publisher, shopkeeper, vinegars, jerry, finland-and-johns-brook, amory-snow) appended. Manual collision fix: the-general-store-shopkeeper lost amv_20 (that hit is Mr. Bowman, a different character).
- Batch 3 (the-old-church-sweep, the-train-conductor, arano, the-meese, julia-and-sam, the-businessman-who-cannot-get-home, fortinbras, stanley-ackers, harveys-grandmother, mr-mitchell) appended. Manual collision fix: the-old-church-sweep lost amv_36 (a different janitor's kit). Batch 2 wording fixed.
- Batch 4 (charles-ledyard, the-bear, russ-taylor, the-lemon-barbers, marjorie-malander, the-white-crow, the-elderly-cart-keeper, carls-mule, leonards-brother, gruel-mcgee) appended. Manual collision fix: the-lemon-barbers lost amv_whisperpraymakeroomlive (generic 'my barber' hit). Batch 4 closes the 40-page set (10 pages with zero indexed lines were skipped: the-blue-jay, the-burier, the-disorganized-face, the-elderly-single-ladies, the-figure-in-the-valiant, the-man-with-two-watches, the-moonshiner, the-old-blackbird, the-woman-in-the-bubble-car).
- Collision pass (chars_collide.py --apply): 358 index-linked episodes evaluated, 285 kept, 73 removed (70 by rule, 3 by hand). Kept whole, because the rule would have left no episode: harveys-grandmother, juergen, neve, the-girl-in-the-clumpster. Open: mononym pages lost main episodes (edna lost amv_19; old-frederick now only the Starlight Express). albert keeps amv_26 by rule (Budgie Halliday within 5 lines, 16:26). first = earliest accepted episode; originals not recoverable (no backup).
- Spoiler fallbacks: 399 tagged to latest episode of the page (161 character pages + 238 other pages). Recheck of the 399 against transcript minutes: 0 name a minute, so nothing to recheck.
