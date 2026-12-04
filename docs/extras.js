/* The rest of the app, for the browser: the guide under the player, Who's here now, the map that follows the show,
   the Sound options, chapter markers, the hold menu, Where was I?, and the hidden features. Loaded after index.html's
   script; it uses that script's globals (EPS, cur, au, heard, store, play, show, go, back, sText, sAt, lagMs...). */
"use strict";
let GUIDE = {}, SOUND = {}, POSTCARDS = [], MUSIC = {}, following = false, curSound = null;
fetch("music.json").then(r => r.json()).then(m => { MUSIC = m; if (cur) fillGuide(cur); }).catch(() => {});   // the player's MUSIC list, as in the app (assets/music.json)
var numbersShowing = false;   // (var: index.html's read-along checks window.numbersShowing)
const wikiWin = () => { try { return $("#wiki").contentWindow; } catch (e) { return null; } };
const openWiki = h => show("wiki", h);

/* ---------- sheets: the app's bottom sheet ---------- */
function sheet(html, wire) {
  $("#sheet").innerHTML = html; $("#sheetBg").style.display = "flex";
  $("#sheet").querySelectorAll("[data-x]").forEach(b => b.addEventListener("click", () => { closeSheet(); const f = wire && wire[b.dataset.x]; if (f) f(); }));
}
const closeSheet = () => { $("#sheetBg").style.display = "none"; };
$("#sheetBg").addEventListener("click", ev => { if (ev.target.id === "sheetBg") closeSheet(); });
const cream = (top, big, body) => `<div class="cream"><div class="top">${esc(top)}</div><div class="big2">${esc(big)}</div><div class="body">${esc(body)}</div></div>`;

/* ---------- wiki names in the script: Who's here now, Where was I? ---------- */
let LINK_RE = null; const LINK_ID = {}, LINK_NAME = {};
function buildLinks(links) {
  const names = [];
  for (const [n, id, title] of links) { if (n.startsWith("Sherwin") || n === "Sleeves") continue; LINK_ID[n] = id; LINK_NAME[id] = title || n; names.push(n); }
  names.sort((a, b) => b.length - a.length);
  LINK_RE = names.length ? new RegExp("(?<![\\w'])(" + names.map(n => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")(?![\\w])", "g") : null;
}
function linkable(epId, pageId) {   // Sean's own serials (Unputdownable) only link to their own pages
  if (!epId.includes("unputdownable")) return true;
  const g = GUIDE[epId]; if (!g) return false;
  return ["people", "places", "things", "stories"].some(k => (g[k] || []).some(x => (Array.isArray(x) ? x[0] : x && x.id) === pageId));
}
const TITLES = new Set(["Captain", "Detective", "Inspector", "Officer", "Dr", "Doctor", "Mr", "Mrs", "Miss", "Ms", "Old", "Young", "Little", "Dear", "Uncle", "Aunt", "Sir", "Lady",
  "Lord", "Professor", "Father", "Brother", "Sister", "Chief", "Sergeant", "Judge", "Major", "General", "Admiral", "Two-Bit"]);
const samePage = (id, word) => Object.entries(LINK_ID).some(([n, i]) => i === id && n.split(/[ -]/).includes(word));   // "Anne" for Anne Sylvie
function partOfLongerName(s, a, b) {   // "Henry" in "Henry David Thoreau" isn't Henry (as the app)
  const w = s.slice(a, b); if (w.includes(" ")) return false;
  const id = LINK_ID[w];
  const nx = /^ ([A-Z][\w'’-]*)/.exec(s.slice(b, b + 40));
  if (nx) return !samePage(id, nx[1]);   // "Smoke Alistair" is Alistair Smoke himself
  const before = s.slice(Math.max(0, a - 40), a), p = /([A-Z][\w'’-]*) $/.exec(before);
  if (!p) return false;
  const head = before.slice(0, p.index).trim(), pw = p[1];
  if (!head || /[.!?"“:;—]$/.test(head)) return false;   // the capitalised word before starts a sentence
  return !(TITLES.has(pw) || /^I['’]/.test(pw) || pw === "I" || LINK_ID[pw] != null || samePage(id, pw));
}
function namesIn(text, epId) {   // [[id, name as said], ...] in order of appearance
  const out = []; if (!LINK_RE || text.startsWith("♪")) return out;
  for (const m of text.matchAll(LINK_RE)) { const id = LINK_ID[m[1]]; if (id && linkable(epId, id) && !partOfLongerName(text, m.index, m.index + m[1].length)) out.push([id, m[1]]); }
  return out;
}
let hereKey = "";
function whosHere(ms) {
  let i = 0; while (i + 1 < sAt.length && sAt[i + 1] * 1000 <= ms) i++;
  const key = cur.id + "#" + i; if (key === hereKey) return; hereKey = key;
  const found = new Map();   // the paragraph being read and the one before, latest mention first
  for (let k = i; k >= Math.max(0, i - 1); k--) { const inP = namesIn(sText[k] || "", cur.id); for (let q = inP.length - 1; q >= 0; q--) if (!found.has(inP[q][0])) found.set(inP[q][0], inP[q][1]); }
  const chips = [...found].slice(0, 8).map(([id, said]) => `<a href="#" data-w="${esc(id)}">${esc(LINK_NAME[id] || said)}</a>`).join("");
  $("#here").innerHTML = chips; $("#hereBox").hidden = !chips;
}
document.addEventListener("click", ev => { const a = ev.target.closest && ev.target.closest("a[data-w]"); if (!a) return; ev.preventDefault(); openWiki(a.dataset.w); });

/* ---------- the guide under the player ---------- */
function fillGuide(e) {
  hereKey = ""; $("#hereBox").hidden = true;
  const g = GUIDE[e.id] || {};
  $("#prem").textContent = g.premise || ""; $("#premBox").hidden = !g.premise;
  const order = [...groups(homeTab(e)).values()].flat(), nx = order[order.findIndex(x => x.id === e.id) + 1];
  $("#upNext").textContent = nx ? "Up next:  " + label(nx) : "";
  let h = "";
  const st = g.stories || [];
  if (st.length) {
    h += `<div class="kick">${st.length === 1 ? "THE STORY" : "THE STORIES"}</div>`;
    for (const o of st) h += `<a class="story" href="#" data-w="${esc(o.id)}">${o.of ? `<span class="part">Part ${o.part} of ${o.of}</span>` : ""}<b>${esc(o.name)}</b>${o.premise ? `<div class="d">${esc(o.premise)}</div>` : ""}<div class="more">Read about the story &rsaquo;</div></a>`;
  }
  const places = g.places || [], maps = places.filter(x => x.length > 2), plain = places.filter(x => x.length <= 2);
  const row = (lab, items, map) => items.length ? `<div class="lab">${lab}</div><div class="chips">${items.map(x => `<a href="#" class="${map ? "map" : ""}" data-w="${esc(map ? x[2] : x[0])}">${map ? "&#9675;  " : ""}${esc(x[1])}</a>`).join("")}</div>` : "";
  const count = (g.people || []).length + places.length + (g.things || []).length;
  if (count) {
    const box = row("PEOPLE", g.people || [], false) + row("PLACES", plain, false) + row("THINGS", g.things || [], false) + row("ON THE MAP", maps, true);
    h += `<div class="kick">IN THIS EPISODE</div>` + (heard.has(e.id) ? box
      : `<div class="reveal" id="reveal"><div class="m"><b>${count} ${count === 1 ? "page" : "pages"} in the wiki</b><div class="d">People, places and things. Hidden until you've heard it, in case they give something away.</div></div><span class="pillb">Show</span></div><div id="revealBox" hidden>${box}</div>`);
  }
  const songs = MUSIC[e.id] || [];   // [artist, song, minute, wiki link]: each row opens the music page at that song
  if (songs.length) h += `<div class="kick">MUSIC</div>` + songs.map(t => `<p style="margin:6px 0"><a href="#" data-w="${esc(t[3])}" style="color:inherit;text-decoration:none"><b>${esc(t[0])}</b>${t[1] ? `  &ndash;  <i>${esc(t[1])}</i>` : ""} <span style="color:var(--acc)">&rsaquo;</span></a></p>`).join("");
  h += `<p style="margin-top:16px"><a href="#" data-w="${esc(e.id.replace(":", "-"))}">&#9776; About this episode in the wiki &rsaquo;</a></p>`;
  $("#guide").innerHTML = h;
  const r = $("#reveal"); if (r) r.onclick = () => { r.remove(); $("#revealBox").hidden = false; };
}

/* ---------- the map, following the show ---------- */
$("#raMap").addEventListener("click", ev => {
  ev.preventDefault(); ev.stopPropagation(); if (!cur) return;
  const id = cur.id.replace(":", "-"), sec = Math.floor(au.currentTime);
  show("wiki", "map");
  const start = () => { const w = wikiWin(); if (w && w.startFollow) { following = true; w.startFollow(id, sec); } };
  const w = wikiWin(); if (w && w.startFollow && w.document.readyState === "complete") start(); else $("#wiki").addEventListener("load", () => setTimeout(start, 50), { once: true });
});
let followSent = 0;
function followTick(t) {
  if (!following || Date.now() - followSent < 1000) return;
  followSent = Date.now();
  const w = wikiWin(); try { if (w && w.followAt) w.followAt(cur.id.replace(":", "-"), Math.floor(t)); } catch (e) {}
}

/* ---------- Sound: music turned down to Sherwin's voice, or skipped; every episode at one level ---------- */
// sound.json per episode: g = dB to bring the voice to one level; m = music [start, end, skipFrom, skipTo (-1 can't), sung, Sherwin sings, turn-down dB]
const MODES = ["Play all music, turned down to Sherwin's voice", "Skip all music", "Skip songs with singing", "Skip songs not sung by Sherwin"];
let userSeek = -1, ourJump = false, settle = 0;
function soundFor(e) { curSound = SOUND[e.id] || null; userSeek = -1; }
au.addEventListener("seeking", () => { if (ourJump) ourJump = false; else userSeek = au.currentTime; });
function soundTick(t) {
  const s = curSound, mode = store.get("music_mode", 0);
  // ponytail: a web page can only turn audio down (no boost without the file's CORS), so quiet episodes stay as they are
  let target = s && store.get("even_volume", true) ? Math.pow(10, Math.min(0, s.g || 0) / 20) : 1;
  for (const r of (s && s.m) || []) {
    const [a, z, from, to, sung, his, db] = r;
    const skip = from >= 0 && (mode === 1 || mode === 2 && sung || mode === 3 && sung && !his);
    if (skip && t >= from && t < to - 2 && !(userSeek >= a - 2 && userSeek < z) && Date.now() > settle) { ourJump = true; settle = Date.now() + 1500; au.currentTime = to; return; }
    if (t >= a - 2 && t < z) target *= Math.pow(10, -(db || 0) / 20);
  }
  try { au.volume = Math.max(0, Math.min(1, au.volume + (target - au.volume) * (target < au.volume ? 0.5 : 0.25))); } catch (e) {}
}
$("#pSound").onclick = () => {
  const mode = store.get("music_mode", 0), even = store.get("even_volume", true);
  sheet(`<h3>Sound</h3><div class="d">For listening at night: the music in each show, and one level for every episode.</div>
    ${MODES.map((m, i) => `<label class="opt"><input type="radio" name="mm" value="${i}"${i === mode ? " checked" : ""}> ${esc(m)}</label>`).join("")}
    <label class="opt"><input type="checkbox" id="even"${even ? " checked" : ""}> Even out the volume between episodes</label>
    <div class="btns"><button class="btn p" data-x="done">Done</button></div>`, {});
  $("#sheet").querySelectorAll("input[name=mm]").forEach(r => r.onchange = () => { store.set("music_mode", +r.value); userSeek = -1; });
  $("#even").onchange = () => store.set("even_volume", $("#even").checked);
};

/* ---------- chapter markers, and the hold menu ---------- */
function markerFor(e) {
  const a = ARCS.find(x => !SERIALS.includes(x.name) && x.parts[0] === e.id); if (!a) return "";
  const chapter = a.name.includes("chapter)");
  const note = (a.note || "").replace(/\s*\((radioghost|from the episodes)[^)]*\)\s*$/, "").replace(" A chapter of the First Account, from the episodes themselves.", "").replace(" The First Account's last chapter, from the episodes themselves.", "").trim();
  return `<div class="marker"><div class="k">${chapter ? "CHAPTER" : "A STORY IN " + a.parts.length + " PARTS"}</div><b>${esc(a.name.replace(" (a First Account chapter)", ""))}</b>${note ? `<i>${esc(note)}</i>` : ""}</div>`;
}
function showMenu(e) {
  if (!e) return;
  const at = store.get("pos:" + e.id, 0), h = heard.has(e.id);
  const act = (x, i, t, d) => `<div class="act" data-x="${x}"><span class="i">${i}</span><div><div class="t">${esc(t)}</div>${d ? `<div class="d">${esc(d)}</div>` : ""}</div></div>`;
  sheet(`<h3>${esc(label(e))}</h3><div class="d">${clock(e.dur || 0)}${h ? " · played" : ""}</div>` +
    act("play", "&#9654;", at > 0 && !h ? "Resume" : "Play", at > 0 && !h ? "From " + clock(at) : "") +
    (at > 0 && !h ? act("start", "&#8634;", "Back to the start", "Clears your place at " + clock(at)) : "") +
    act("heard", "&#10003;", h ? "Mark as not heard" : "Mark as heard", "") + act("wiki", "&#9776;", "About this episode in the wiki", ""), {
    play: () => play(e), wiki: () => openWiki(e.id.replace(":", "-")),
    start: () => { store.set("pos:" + e.id, 0); render(); },
    heard: () => { if (h) { heard.delete(e.id); store.set("heard", [...heard]); pushHeard(); } else heardMaybe(e); render(); } });
}

/* ---------- Where was I? Back after a while (12 hours): the last of what you heard, in Sherwin's own words ---------- */
async function showWhere() {
  const e = EPS.find(x => x.id === store.get("last")); if (!e || !inline(e)) return;
  const pos = store.get("pos:" + e.id, 0), seen = store.get("seen:" + e.id, 0), away = Date.now() - seen;
  if (pos < 20 || heard.has(e.id) || !seen || away < 12 * 3600e3) return;
  let rows = [];
  try { rows = (await fetch("scripts/" + e.id.replace(":", "_") + ".txt").then(r => r.ok ? r.text() : "")).split("\n").filter(l => l.includes("\t")).map(l => [+l.slice(0, l.indexOf("\t")), l.slice(l.indexOf("\t") + 1)]); } catch (x) { return; }
  if (!rows.length) return;
  const ms = pos * 1000 + (OFFSETS[e.id] != null ? OFFSETS[e.id] : OFFSETS._default);
  let i = 0; while (i + 1 < rows.length && rows[i + 1][0] * 1000 <= ms) i++;
  const t0 = rows[i][0] * 1000, t1 = i + 1 < rows.length ? rows[i + 1][0] * 1000 : t0 + 60000, curP = rows[i][1];
  const cut = Math.round(curP.length * Math.max(0, Math.min(1, (ms - t0) / Math.max(1, t1 - t0))));
  let end = curP.indexOf(" ", cut); if (end < 0) end = curP.length;
  let before = i > 0 && !rows[i - 1][1].startsWith("♪") ? rows[i - 1][1] : "";
  if (before.length > 260) before = "…" + before.slice(-260).replace(/^\S*\s/, " ");
  const last = curP.slice(0, end), lp = Math.max(last.lastIndexOf(". "), last.lastIndexOf(", "), last.lastIndexOf("? "), last.lastIndexOf("! "));
  const hl = lp > 0 ? lp + 2 : 0, hrs = Math.floor(away / 3600e3);
  const who = [...new Map(namesIn(before + " " + last, e.id).map(([id, s]) => [id, LINK_NAME[id] || s])).values()].slice(0, 4);
  const w = $("#where"); w.hidden = false;
  w.innerHTML = `<div class="h"><span class="k" style="color:var(--pill)">WHERE WAS I?</span><span class="d">${esc(label(e))} · stopped at ${clock(pos)} · ${hrs < 24 ? hrs + " hours ago" : Math.floor(hrs / 24) + (hrs < 48 ? " day" : " days") + " ago"}</span><button id="wX" aria-label="Dismiss" style="font-size:1.3rem;color:var(--dim)">&times;</button></div>
    <p>${esc(before)} ${esc(last.slice(0, hl))}<mark>${esc(last.slice(hl))}</mark>${end < curP.length ? " …" : ""}</p>${who.length ? `<div class="d">With ${who.map(esc).join(" · ")}</div>` : ""}
    <div class="btns"><button class="btn p" id="wGo">Pick up here</button><button class="btn" id="wBack">From a bit earlier</button></div>`;
  $("#wX").onclick = () => { w.hidden = true; store.set("seen:" + e.id, Date.now()); };
  $("#wGo").onclick = () => { w.hidden = true; play(e); };
  $("#wBack").onclick = () => { w.hidden = true; play(e, Math.max(0, pos - 30)); };
}

/* ---------- hidden features: found by listening ---------- */
const has = k => store.get("secret_" + k, false);
const setSecret = k => { store.set("secret_" + k, true); pushSecrets(); };
function member() {   // yours for good: three digits, made once (never 34, which was Kevin Kobasic's)
  let m = store.get("member", 0);
  if (!m) { do m = 100 + Math.floor(Math.random() * 900); while (m === 34); store.set("member", m); }
  return m;
}
function secretsStr() {
  const o = [], rank = heard.has("amv:12") ? 3 : heard.has("amv:6") ? 2 : heard.has("amv:4") ? 1 : 0;
  if (rank) o.push("stalwart:" + rank, "member:" + member());
  if (has("numbers")) o.push("numbers");
  for (let i = 1; i <= 7; i++) if (has("post" + i)) o.push("post:" + i);
  const door = doorOpensAt(); if (door) o.push("door:" + Math.floor(door / 1000));
  const xmas = store.get("christmas_years", ""); if (xmas) o.push("christmas:" + xmas);
  if (has("admiral")) o.push("admiral:" + member());
  return o.join(",");
}
function pushSecrets() { const w = wikiWin(); try { if (w && w.setSecrets) { w.setSecrets(secretsStr()); if (w.route) w.route(); } } catch (e) {} }
function checkSecrets() {   // anything newly earned arrives, one reveal at a time, never over someone listening
  if (!EPS.length || ST.player || ST.script) return;
  const ranks = ["amv:4", "amv:6", "amv:12"];
  let earned = 0; ranks.forEach((r, i) => { if (heard.has(r) && !has("rank" + (i + 1))) earned = i + 1; });
  if (earned) { for (let r = 1; r <= earned; r++) store.set("secret_rank" + r, true); pushSecrets(); return revealStalwart(earned); }
  for (let i = 1; i <= 7; i++) if (heard.has("amv:thebellwetherdispatch" + i) && !has("post" + i)) { setSecret("post" + i); return revealPostcard(i); }
  const door = doorOpensAt();
  if (door && !store.get("door_told", false)) { store.set("door_told", true); return revealDoor(false); }
  if (door && Date.now() >= door && !store.get("door_told_open", false)) { store.set("door_told_open", true); return revealDoor(true); }
  if (heard.has("amv:60") && !has("admiral")) { setSecret("admiral"); return revealAdmiral(); }
}

/* Chapter 30: finishing AMV 37 starts a seven-day wait, as Chapter 29 asks; then the door gives way */
function doorOpensAt() {
  if (!heard.has("amv:37")) return 0;
  let since = store.get("door_since", 0);
  if (!since) { since = Date.now(); store.set("door_since", since); }
  return since + 7 * 864e5;
}
const doorDaysLeft = () => Math.max(0, Math.ceil((doorOpensAt() - Date.now()) / 864e5));
function afterRow(e) {   // AMV 38, as a door, right after AMV 37
  if (e.id !== "amv:37" || !doorOpensAt()) return "";
  const open = Date.now() >= doorOpensAt(), left = doorDaysLeft();
  return `<div class="doorrow${open ? " open" : ""}" data-w="chapter30" role="button"><div class="dr"></div><div class="m"><div class="t">AMV 38: Chapter 30</div><div class="d">${open ? "The door gave way. Read Chapter 30 &rsaquo;" : "A bit too heavy to open, or even perhaps locked &middot; " + left + (left === 1 ? " day" : " days")}</div></div></div>`;
}
document.addEventListener("click", ev => { const d = ev.target.closest && ev.target.closest(".doorrow"); if (d) { ev.stopPropagation(); openWiki("chapter30"); } }, true);
function revealDoor(open) {
  sheet(`<h3>${open ? "The door gave way." : "A door, a bit too heavy to open."}</h3><div class="d">${open ? "A week has passed, and you still feel inclined. Chapter 30 is open." : "Chapter 29 asks you to put the book down, and come back for Chapter 30 only if, a week later, you still feel inclined. It's in the list, after AMV 37."}</div>
    ${cream("THE WAY OF KEIR LOWRY", "Chapter 30", "A Pilgrimage to the Sangre di Cristo" + (open ? "" : "\n" + doorDaysLeft() + " days to go"))}
    <div class="btns"><button class="btn" data-x="later">Later</button><button class="btn p" data-x="open">${open ? "Read Chapter 30" : "Look at the door"}</button></div>`, { open: () => openWiki("chapter30") });
}

/* The Admiral's Lounge: after AMV 60, Barnaby's invitation */
function revealAdmiral() {
  sheet(`<h3>An invitation</h3><div class="d">\u201cCome learn the secrets of the Admirals.\u201d Barnaby James, books.</div>
    <div class="cream" style="background:#f6f1e4;transform:rotate(1.2deg)"><div class="top">ADMIRAL'S LOUNGE \u00b7 BOARDING PASS</div><div class="big2">No. ${member()}</div><div class="body">FLIGHT 19 \u00b7 REAR CABIN DOOR\nClass: Admiral\nShoes and socks off.</div></div>
    <div class="btns"><button class="btn" data-x="later">Later</button><button class="btn p" data-x="open">Open the door</button></div>`, { open: () => openWiki("admirals") });
}

/* Christmas Eve: Steve King's last broadcast, on the night itself (24 Dec, 5 pm to 3 am) */
function christmasEve(d = new Date()) {
  if (store.get("dev_xmas", false)) return true;
  return d.getMonth() === 11 && (d.getDate() === 24 && d.getHours() >= 17 || d.getDate() === 25 && d.getHours() < 3);
}
function heardOnAir() {
  const d = new Date(); if (d.getDate() === 25) d.setDate(24);
  const y = String(d.getFullYear()), ys = store.get("christmas_years", "");
  if (!ys.split("+").includes(y)) { store.set("christmas_years", ys ? ys + "+" + y : y); pushSecrets(); }
}
function fillOnAir() {
  const el = $("#onair"), on = christmasEve(); el.hidden = !on; if (!on) return;
  el.innerHTML = `<div class="air"><i></i>ON AIR &middot; CHRISTMAS EVE</div><div class="dial"><span>540</span><span>600</span><span>700</span><span>900</span><span>1200</span><span>1600</span><b></b></div>
    <h3>Steve \u201cThe Sledgehammer\u201d King</h3><p>His last broadcast, live tonight. Three calls are coming in.</p><button class="btn p">&#9654;&nbsp; Tune in</button>`;
  el.onclick = () => { const w = EPS.find(e => e.id === "amv:whisperpraymakeroomlive"); if (w) { heardOnAir(); play(w); } };
}

/* The lost and found (after Whisper, Pray, Make Room): shows left halfway and untouched for 14 days */
function fillLost() {
  const el = $("#lost");
  const lost = !heard.has("amv:whisperpraymakeroomlive") ? [] : EPS.filter(e => {
    const seen = store.get("seen:" + e.id, 0);
    return store.get("pos:" + e.id, 0) > 60 && !heard.has(e.id) && seen && Date.now() - seen > 14 * 864e5 && !store.get("lost_gone:" + e.id, false) && !(cur && cur.id === e.id);
  });
  el.hidden = !lost.length; if (!lost.length) return;
  el.innerHTML = `<div class="k">THE LOST AND FOUND</div><div class="q">\u201cThat's where everything ends up.\u201d \u2014 Steve King</div><div class="shelf">${lost.map(e => {
    const days = Math.floor((Date.now() - store.get("seen:" + e.id, 0)) / 864e5);
    return `<div class="tile" data-id="${esc(e.id)}"><div class="im"><img src="${esc(art(e))}" alt=""><span class="tag">LOST ${clock(store.get("pos:" + e.id, 0))}</span></div><div class="t">${esc(label(e))}</div><div class="d" style="font-size:.75rem">${days < 21 ? days + " days ago" : Math.floor(days / 7) + " weeks ago"}</div><button class="gone" data-gone="${esc(e.id)}">Let it go</button></div>`; }).join("")}</div>`;
  el.onclick = ev => {
    const g = ev.target.closest("[data-gone]"); if (g) { store.set("lost_gone:" + g.dataset.gone, true); fillLost(); return; }
    const t = ev.target.closest(".tile"); if (t) play(EPS.find(e => e.id === t.dataset.id));
  };
}
// while it's Christmas Eve, tuning in any other way counts too
setInterval(() => { if (christmasEve() && cur && cur.id === "amv:whisperpraymakeroomlive" && !au.paused) heardOnAir(); }, 30000);
function revealStalwart(rank) {
  const name = ["", "Recruit", "Recorder", "Stalwart"], line = ["", "A man with a tape recorder has been asking about you.", "You record what others say, and say nothing yourself.", "The outfit fits. The file is open."];
  const first = !store.get("stalwart_told", false); store.set("stalwart_told", true);
  const date = new Date().toLocaleDateString("en-US", { day: "numeric", month: "long", year: "numeric" });
  sheet(`<h3>${first ? "You have been noticed." : "A new rank: " + name[rank]}</h3><div class="d">${line[rank]}</div>${cream("THE STALWARTS", "No. " + member(), name[rank].toUpperCase() + "\n" + date)}
    <div class="btns"><button class="btn" data-x="later">Later</button><button class="btn p" data-x="open">Open the file</button></div>`, { open: () => openWiki("stalwart") });
}
function revealPostcard(n) {
  const f = (POSTCARDS[n - 1] || {}).forecast || "";
  sheet(`<h3>A postcard has arrived</h3><div class="d">The Bellwether Dispatch, No. ${n}. ${n < 7 ? (7 - n) + " still to come." : "That's all seven."}</div>${cream("THE BELLWETHER DISPATCH · No. " + n, "LEMON, N.H.", "FORECAST — " + f + "\n— R. Vinegar")}
    <div class="btns"><button class="btn" data-x="later">Later</button><button class="btn p" data-x="open">${n === 7 ? "Open the post office" : "Open the album"}</button></div>`, { open: () => openWiki("postcards") });
}
// the numbers station: after AMV 42, once a night between 10 pm and 4 am, the numbers drift across the read-along card
function maybeNumbers() {
  if (numbersShowing || !heard.has("amv:42") || au.paused) return;
  const d = new Date(), h = d.getHours(); if (!(h >= 22 || h < 4)) return;
  if (h < 4) d.setDate(d.getDate() - 1);
  const night = d.toDateString(); if (store.get("numbers_night", "") === night) return;
  store.set("numbers_night", night); numbersShowing = true;
  const at = $("#raAt"), was = at.textContent;
  at.style.transition = "opacity 1.5s"; at.style.fontFamily = "ui-monospace, monospace"; at.style.opacity = 0;
  at.textContent = "4 · 8 · 15 · 16 · 23 · 42"; requestAnimationFrame(() => at.style.opacity = .8);
  setTimeout(() => { at.style.opacity = 0; setTimeout(() => { at.style.fontFamily = ""; at.textContent = was; at.style.opacity = 1; numbersShowing = false; raKey = ""; }, 1500); }, 8000);
}
/* ---------- every tick of the player ---------- */
let seenSaved = 0;
function extrasTick(t) {
  if (!cur) return;
  if (sText.length) whosHere(t * 1000 + lagMs);
  followTick(t); soundTick(t); maybeNumbers();
  if (!au.paused && Date.now() - seenSaved > 4000) { seenSaved = Date.now(); store.set("seen:" + cur.id, Date.now()); }
}
