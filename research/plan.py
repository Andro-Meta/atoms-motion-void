"""Build research/plan.html: the AMV project tracker. Task statuses live in TASKS below (edit them);
transcript / summary / script progress is read from the files, so it is always current.
Run from amv-app:  python research/plan.py"""
import html, json, os, re, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..")

# (status, text, note)   status: done | doing | todo | ask
TASKS = {
    "App": [
        ("done", "Offline downloads: per show, Download all, Downloaded tab, storage used, delete", "Own downloader with resume; MD5-checked against the server copy"),
        ("done", "Notification and lock-screen controls: ⏮  −15  ⏯  +30  ⏭", "Compact view −15 / ⏯ / +30"),
        ("done", "New UI: Continue card, sticky tabs, mini player, full player", ""),
        ("done", "Stories tab with 7 arcs Sean names himself; arc labels on rows", ""),
        ("done", "First Account / Second Account / Later episodes headings", ""),
        ("done", "New-episode notifications (feed checked every 6 h)", "Starts once the app has been opened after updating"),
        ("done", "Script view: follows along, tap a paragraph to jump there", "Works for every show that has a transcript"),
        ("done", "Bundle every corrected script into the app (v1.3), send the APK", "Phone not reachable for wireless install; APK sent"),
        ("done", "Night Stories card corrected to AMV 50–54 (chapters One to Five)", ""),
        ("done", "Story cards for The First Account (1–24) and Night Stories (50–52); Fingerprints fixed to 48 → 49 → Montminny", "All three named by Sean on his blog"),
        ("done", "Chapter cards inside the First Account: Barrel-Bain (13–18) and Mr. Grave (19–24)", "Labelled as chapters, from the episodes themselves"),
    ],
    "Transcripts and scripts": [
        ("done", "Whisper (medium, RTX 4090) on every episode and special", "All 72 shows transcribed"),
        ("done", "Clean-up into paragraphs, name fixes, chorus de-duplication", "research/make_scripts.py, has a self-check"),
        ("done", "Name list: 79 names, 107 mis-hearings, from Sean's own spellings", "research/names.json, applied to scripts and wiki"),
        ("done", "Proofread every transcript (names, mis-hearings, songs marked, whisper loops removed)", "All 72 in research/fixed/, each checked: titles, timestamps, no lost text, no known misspellings"),
        ("done", "Restore sentence punctuation where whisper dropped it (≈1,150 lines in 13 shows)", "Checked word-for-word against backups: punctuation only, no word changed"),
        ("done", "Song credits Sherwin reads out on air, added to the Music page", "Only AMV 32 ends with a spoken credit list (adds James Cagney, Tchaikovsky, Joan as Policewoman, Max Richter); every other show credits its music only in the written blurb"),
        ("done", "Re-listen with whisper large-v3 to the 171 [unclear] spots and 65 silent stretches", "Recovered 44 lines (AMV 1's 'first word was facetious' passage, an AMV 27 monologue, lines in AMV 24 and 26); 6 [unclear] filled; 165 stay marked because even large-v3 can't make them out; checked: no existing line changed"),
        ("done", "Second re-listen of the remaining [unclear] with the music removed (Demucs) and 30 s of context", "65 more filled (165 → 100); the 100 left show as '…' in the app; checked: no other word changed"),
        ("done", "Offline wiki and per-episode song lists inside the app", "☰ Wiki on the home screen; Music + 'About this episode in the wiki' in the player"),
    ],
    "The story": [
        ("done", "Piece together the First Account (AMV 1–24) as one story", "research/first-account.md: main line runs 4 → 6 → 12 → 13–24; 7–8 and 10–11 are side tales"),
        ("done", "Follow threads that reach past 24 (Westbrook Pt 3 in AMV 43, the Stalwarts)", "Wiki: The Exponent of Westbrook, The Stalwarts series (a companion with a time loop, not a continuation)"),
        ("done", "Summaries of all 72 shows", "research/summaries/"),
    ],
    "Wiki": [
        ("done", "Collect facts from atomsmotion.com and radioghost.com", "research/sites.md, every fact sourced"),
        ("done", "Lost Episodes dossier: the record, the AMV 38 preview, Chapter 30, the Sack Cloth song's three lives, six labelled theories", ""),
        ("done", "201 pages: characters, places, things, societies, themes, stories, all linked", "Infoboxes, what-links-here, who's in each episode; one red link left (Old Town Hall)"),
        ("done", "Hidden spoilers (tap to reveal, or show all), search, random page", ""),
        ("done", "Final accuracy pass: every page checked against the transcripts", "≈100 factual fixes, wrong timestamps corrected, spoiler leaks closed, quotes trimmed, stale lines removed"),
        ("done", "Final wiki published", "https://claude.ai/artifact/HfcmveA6XqK8KjAFRqnRb2 — share it from its Share menu"),
    ],
}
FINDINGS = [
    "Sean's episodes page on radioghost.com says the first 24 episodes are The First Account, and that from about Episode 3 or 4 it becomes one big story. The Second Account is mostly stand-alone.",
    "AMV 38 and 39 were written in 2009 but never produced (Sean's 2012 post 'The Lost AMV episodes'). 38 was The Orwell Storyteller, Part 3; 39 was a stand-alone story.",
    "Sean's blog also names Fingerprints of the Fallen Down (AMV 48–49) and Night Stories (AMV 50–52). Numbers aren't release order: 40–45 were subscriber-only in 2011 and public only in 2018.",
    "Left unfinished: Bellwether Dispatch (7 of 8 posted), Unputdownable (stops at Ch 5), One Fell Swoop (Ch 8), Fingerprints (no Part Three or #2).",
    "No scripts or transcripts exist online, so whisper is the only source of the full text.",
]


def shows():
    d = json.load(open(os.path.join(APP, "assets", "episodes.json"), encoding="utf-8"))
    out = []
    for e in d["episodes"]:
        name = re.sub(r"[^A-Za-z0-9]", "_", e["id"])
        legacy = "AMV%02d" % e["n"] if not e["special"] else None
        tr = os.path.exists(os.path.join(HERE, "transcripts", name + ".txt")) or (legacy and os.path.exists(os.path.join(HERE, "transcripts", legacy + ".txt")))
        su = any(os.path.exists(os.path.join(HERE, "summaries", f + ".md")) for f in [name] + ([legacy] if legacy else []))
        sc = os.path.exists(os.path.join(APP, "assets", "scripts", name + ".txt"))
        out.append((("AMV %d" % e["n"]) if not e["special"] else e["title"], e["special"], e["n"], bool(tr), bool(su), sc))
    return out


def main():
    S = shows()
    eps = [s for s in S if not s[1]]
    n_tr, n_su, n_sc = sum(s[3] for s in S), sum(s[4] for s in S), sum(s[5] for s in S)
    tot = len(S)
    esc = html.escape
    label = {"done": "Done", "doing": "In progress", "todo": "To do", "ask": "Needs your OK"}
    blocks = []
    for sec, items in TASKS.items():
        lis = "".join('<li class="t %s"><span class="pill">%s</span><div><div class="tx">%s</div>%s</div></li>'
                      % (st, label[st], esc(t), '<div class="note">%s</div>' % esc(n) if n else "") for st, t, n in items)
        blocks.append('<section><h2>%s</h2><ul class="tasks">%s</ul></section>' % (esc(sec), lis))

    def cell(s):
        state = "su" if s[4] else "tr" if s[3] else "no"
        acc = s[2] <= 24 and not s[1]
        return '<div class="c %s%s" title="%s"><span>%s</span></div>' % (state, " fa" if acc else "", esc(s[0]), s[2] if not s[1] else "S")
    grid = "".join(cell(s) for s in eps)
    specials = "".join('<li class="%s">%s<span>%s</span></li>' % ("su" if s[4] else "tr" if s[3] else "no", esc(s[0]),
                       "summarised" if s[4] else "transcribed" if s[3] else "waiting") for s in S if s[1])
    now = datetime.datetime.now().strftime("%b %d, %H:%M")
    page = TEMPLATE.format(now=now, n_tr=n_tr, n_su=n_su, n_sc=n_sc, tot=tot,
                           p_tr=100 * n_tr // tot, p_su=100 * n_su // tot, p_sc=100 * n_sc // tot,
                           blocks="".join(blocks), grid=grid, specials=specials,
                           findings="".join("<li>%s</li>" % esc(f) for f in FINDINGS))
    open(os.path.join(HERE, "plan.html"), "w", encoding="utf-8").write(page)
    print("plan.html: %d/%d transcribed, %d summarised, %d scripts" % (n_tr, tot, n_su, n_sc))


TEMPLATE = """<title>AMV Project Plan</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Public+Sans:wght@400;600&family=IBM+Plex+Mono:wght@500&display=swap">
<style>
/* Layout: one reading column; a status strip, then workstreams, then the per-episode grid */
:root {{ --bg:#f6f2ee; --panel:#fffdfb; --fg:#2a211d; --dim:#7a6b62; --line:#e4d9d1; --accent:#b4472f;
  --done:#3f7d58; --doing:#b07a12; --ask:#7552a8; --todo:#8c7f77;
  --display:'Fraunces', Georgia, serif; --body:'Public Sans', system-ui, sans-serif; --mono:'IBM Plex Mono', ui-monospace, monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#16110f; --panel:#201a17; --fg:#f0e8e1; --dim:#a8998f; --line:#3a2f2a; --accent:#e0745a;
  --done:#6cbf8c; --doing:#e2ae47; --ask:#b49ae0; --todo:#a2958c; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#16110f; --panel:#201a17; --fg:#f0e8e1; --dim:#a8998f; --line:#3a2f2a; --accent:#e0745a;
  --done:#6cbf8c; --doing:#e2ae47; --ask:#b49ae0; --todo:#a2958c; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.55 var(--body); }}
.wrap {{ max-width:860px; margin:0 auto; padding-block:28px 64px; padding-left:max(16px, env(safe-area-inset-left,0px)); padding-right:max(16px, env(safe-area-inset-right,0px)); display:grid; gap:28px; }}
h1 {{ font:600 2.1rem/1.1 var(--display); margin:0; text-wrap:balance; }}
h2 {{ font:600 1.25rem/1.2 var(--display); margin:0 0 10px; }}
.sub {{ color:var(--dim); margin-top:6px; }}
.meters {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; }}
.m {{ background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:12px 14px; }}
.m b {{ font:600 1.5rem var(--display); font-variant-numeric:tabular-nums; }}
.m .k {{ font:500 .72rem var(--mono); letter-spacing:.08em; text-transform:uppercase; color:var(--dim); }}
.bar {{ height:6px; background:var(--line); border-radius:3px; margin-top:8px; overflow:hidden; }} .bar i {{ display:block; height:100%; background:var(--accent); }}
ul {{ margin:0; padding:0; list-style:none; }}
.tasks {{ display:grid; gap:2px; background:var(--panel); border:1px solid var(--line); border-radius:10px; overflow:hidden; }}
.t {{ display:grid; grid-template-columns:112px 1fr; gap:12px; padding:10px 14px; border-top:1px solid var(--line); align-items:start; }}
.t:first-child {{ border-top:0; }}
.pill {{ font:500 .7rem var(--mono); letter-spacing:.05em; text-transform:uppercase; padding:3px 8px; border-radius:20px; border:1px solid currentColor; justify-self:start; white-space:nowrap; }}
.done .pill {{ color:var(--done); }} .doing .pill {{ color:var(--doing); }} .todo .pill {{ color:var(--todo); }} .ask .pill {{ color:var(--ask); }}
.done .tx {{ color:var(--dim); }}
.note {{ color:var(--dim); font-size:.86rem; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(40px,1fr)); gap:5px; }}
.c {{ aspect-ratio:1; max-width:100%; border-radius:6px; display:grid; place-items:center; font:500 .8rem var(--mono); border:1px solid var(--line); background:var(--panel); color:var(--dim); }}
.c.tr {{ background:color-mix(in srgb, var(--doing) 22%, var(--panel)); color:var(--fg); }}
.c.su {{ background:color-mix(in srgb, var(--ask) 28%, var(--panel)); color:var(--fg); }}
.c.sc {{ background:color-mix(in srgb, var(--done) 30%, var(--panel)); color:var(--fg); }}
.c.fa {{ outline:2px solid var(--accent); outline-offset:-2px; }}
.legend {{ display:flex; flex-wrap:wrap; gap:14px; color:var(--dim); font-size:.84rem; margin-top:10px; }}
.legend span::before {{ content:""; display:inline-block; width:11px; height:11px; border-radius:3px; margin-right:6px; vertical-align:-1px; border:1px solid var(--line); background:var(--k); }}
.sp li {{ display:flex; justify-content:space-between; gap:12px; padding:7px 0; border-top:1px solid var(--line); }}
.sp li span {{ font:500 .75rem var(--mono); text-transform:uppercase; color:var(--dim); }}
.sp li.sc span {{ color:var(--done); }} .sp li.su span {{ color:var(--ask); }} .sp li.tr span {{ color:var(--doing); }}
.find li {{ padding:8px 0 8px 14px; border-left:3px solid var(--accent); margin:6px 0; }}
.missing {{ color:var(--dim); font-size:.88rem; margin-top:8px; }}
</style>
<div class="wrap">
<header><h1>Atoms, Motion &amp; the Void: project plan</h1>
<div class="sub">The app, full transcripts, the story pieced together, and a fan wiki. Updated {now}.</div></header>
<div class="meters">
<div class="m"><div class="k">Transcribed</div><b>{n_tr}</b> / {tot}<div class="bar"><i style="width:{p_tr}%"></i></div></div>
<div class="m"><div class="k">Summarised</div><b>{n_su}</b> / {tot}<div class="bar"><i style="width:{p_su}%"></i></div></div>
<div class="m"><div class="k">Scripts in the app</div><b>{n_sc}</b> / {tot}<div class="bar"><i style="width:{p_sc}%"></i></div></div>
</div>
<section><h2>What we've learned</h2><ul class="find">{findings}</ul></section>
{blocks}
<section><h2>Episodes</h2>
<div class="grid">{grid}</div>
<div class="legend"><span style="--k:var(--panel)">Waiting</span><span style="--k:color-mix(in srgb,var(--doing) 22%,var(--panel))">Transcribed</span><span style="--k:color-mix(in srgb,var(--ask) 28%,var(--panel))">Summarised</span><span style="--k:var(--accent)">Outlined: First Account (1–24)</span></div>
<div class="missing">Not in the grid: AMV 38 and 39, never released.</div>
</section>
<section><h2>Specials</h2><ul class="sp">{specials}</ul></section>
</div>
"""

if __name__ == "__main__":
    main()
