package com.sherwinsleeves.amv;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.AbsListView;
import android.widget.BaseAdapter;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.List;

/**
 * Atoms, Motion & the Void - every episode and special, audio only. The show's page (Continue card, Episodes / Specials /
 * Downloaded tabs, every show with its art, description, progress and a download button), a mini player along the bottom,
 * and the full player.
 */
public final class MainActivity extends Activity {
    static final int BG = 0xFF0F1114, CARD = 0xFF16191E, LINE = 0xFF2A2E35, FG = 0xFFE9E3D8, DIM = 0xFF9A9184, ACCENT = 0xFFE8A33D, ON_GOLD = 0xFF1A1410;   // the redesign palette (tokens in the redesign brief)
    static final Object TOOLS = new Object();   // the row under the tabs: counts + Download all / Delete all
    static final String[] TABS = {"Episodes", "Specials"};

    /**
     * Stories told across several shows, in story order: name | short row label (blank = none) | episode ids | note.
     * Arcs Sean names himself (his titles and descriptions), plus chapters of the First and Second Accounts Michael asked for. Adding one is one line.
     */
    static final String[] ARCS = {
        "The First Account||amv:4 amv:5 amv:6 amv:7 amv:8 amv:9 amv:10 amv:11 amv:12 amv:13 amv:14 amv:15 amv:16 amv:17 amv:18 amv:19 amv:20 amv:21 amv:22 amv:23 amv:24|The one big story, from AMV 4 (Branson recruits Sherwin) to AMV 24. Sean files AMV 1–24 as the First Account and says the serial begins “at about Episode 3 or 4”; AMV 1–3 stand on their own.  (radioghost.com/?page_id=58)",
        "Barrel-Bain (a First Account chapter)|Barrel-Bain|amv:13 amv:14 amv:15 amv:16 amv:17 amv:18|Sherwin trades lives with the playwright Artur Barrel-Bain. A chapter of the First Account, from the episodes themselves.",
        "Mr. Grave (a First Account chapter)|Mr. Grave|amv:19 amv:20 amv:21 amv:22 amv:23 amv:24|The Morphine Ghost, the Bildeberg Silka and the journey north to Westbrook. The First Account's last chapter, from the episodes themselves.",
        "The Exponent of Westbrook|Westbrook|amv:9 amv:23 amv:43|",
        "Arrival on Marked Mountain (a Second Account chapter)|Arrival|amv:25 amv:26 amv:27|Sherwin's first days in Lemon, and what came with the cabin: the hail-dented car, Albert's mailbox, the old map of the seven lakes.",
        "The Race Car Robber|Race Car Robber|amv:28 amv:29|",
        "Half a Hermit (a Second Account chapter)|Half a Hermit|amv:30 amv:31|Two rituals of a man alone: the Christmas skate and the letter to Miss Patton, and the newspaper he hides from himself.",
        "The Holiday Specials (a Second Account chapter)|Holiday Specials|amv:32 amv:33 amv:34 amv:35|Lemon's year: the fireworks night, the Demon of Lemon Festival, the Railway Club's Thanksgiving dinner (the 2008 NHPR specials), and Lemay's Last Case as a coda.",
        "The Orwell Storyteller|Orwell Storyteller|amv:36 amv:37|Part 3 (AMV 38) was written in 2009 but never produced.  (radioghost.com/?p=1883)",
        "The Stalwarts|Stalwarts|amv:40 amv:41 amv:42 amv:43 amv:44 amv:45|A six-part series, never before publicly released.",
        "Lemon's Eccentrics (a Second Account chapter)|Lemon's Eccentrics|amv:46 amv:47|Back in Lemon after the series: Flip Hackery and the Goose Hollow sisters, then Sheriff Ray and the Flashlight Jaspers.",
        "The Fingerprints of the Fallen Down|Fingerprints|amv:48 amv:49|A metaphysical murder mystery: Part One (AMV 48) and Part Two (AMV 49). No Part Three followed; the 2020 Montminny special only shares the title.  (radioghost.com/?p=2053, ?p=2495)",
        "Night Stories|Night Stories|amv:50 amv:51 amv:52 amv:53 amv:54|Sean calls AMV 50 and 51 “Night Stories”, to be heard at night before bed; the episodes count their chapters through to Chapter Five (AMV 54).  (radioghost.com/?p=2807, ?p=2817)",
        "The Bellwether Dispatch||amv:thebellwetherdispatch1 amv:thebellwetherdispatch2 amv:thebellwetherdispatch3 amv:thebellwetherdispatch4 amv:thebellwetherdispatch5 amv:thebellwetherdispatch6 amv:thebellwetherdispatch7|",
        "The Old Numbers||amv:oldnumber7 amv:oldnumber8 amv:oldnumber9 amv:oldnumber10 amv:oldnumber12|Sherwin before AMV 1 (2007–08), outside the story. Only these five survive: Old Number 5 was never posted, and 1–4, 6 and 11 are gone from Sean's site.",
        "One Fell Swoop||amv:onefellswoopchapters1through4 amv:onefellswoopchapters58|An Alistair Smoke mystery.",
        "Unputdownable||amv:unputdownablechapter1 amv:unputdownablechapter2 amv:unputdownablechapter3 amv:unputdownablechapter4 amv:unputdownablechapter5|Sean's science-fiction serial (2024), outside the AMV story; AMV 13 only shares the title. Chapters 1–5 were posted; the rest never followed.  (radioghost.com/?p=3028)",
    };

    /** Arcs that are whole serials: each is its own fold in the Episodes/Specials list (with every part, specials included), so not repeated under Stories. */
    static final java.util.Set<String> SERIALS = new java.util.HashSet<>(java.util.Arrays.asList(
        "The First Account", "The Fingerprints of the Fallen Down", "Night Stories", "The Bellwether Dispatch", "The Old Numbers", "One Fell Swoop", "Unputdownable"));
    /** Specials that belong beside an episode: shown in the Episodes list right after it, with a note on the row. */
    static final String[][] BESIDE = {{"amv:captainatomic", "amv:45", "The serial played in AMV 45"}};
    /** Notes for specials that belong to the AMV world but to no serial. */
    static final String[][] NOTES = {{"amv:thefingerprintsofthefallendown1montminny", "A Lemon story, told by Sean"}};
    /** Who tells it: Sherwin, except the stories Sean tells himself (as the wiki's pages say). */
    /** The day it was posted, from the feed's pubDate ("Tue, 19 May 2020 ..." -> "19 May 2020"); "" if not known. */
    static String day(Episode e) {
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("\\d{1,2} \\w{3} \\d{4}").matcher(e.date == null ? "" : e.date);
        return m.find() ? m.group().replaceFirst("^0", "") : "";
    }

    /** Chips left to right, wrapping onto a new line when the next one won't fit (Android has no flow layout). */
    static final class Flow extends ViewGroup {
        final int gap;
        Flow(android.content.Context c, int gap) { super(c); this.gap = gap; }
        @Override protected void onMeasure(int ws, int hs) {
            int w = MeasureSpec.getSize(ws) - getPaddingLeft() - getPaddingRight(), x = 0, y = 0, line = 0;
            for (int i = 0; i < getChildCount(); i++) {
                View v = getChildAt(i);
                if (v.getVisibility() == GONE) continue;
                measureChild(v, MeasureSpec.makeMeasureSpec(w, MeasureSpec.AT_MOST), hs);
                if (x > 0 && x + v.getMeasuredWidth() > w) { x = 0; y += line + gap; line = 0; }
                x += v.getMeasuredWidth() + gap; line = Math.max(line, v.getMeasuredHeight());
            }
            setMeasuredDimension(MeasureSpec.getSize(ws), y + line + getPaddingTop() + getPaddingBottom());
        }
        @Override protected void onLayout(boolean changed, int l, int t, int r, int b) {
            int w = r - l - getPaddingLeft() - getPaddingRight(), x = 0, y = 0, line = 0;
            for (int i = 0; i < getChildCount(); i++) {
                View v = getChildAt(i);
                if (v.getVisibility() == GONE) continue;
                if (x > 0 && x + v.getMeasuredWidth() > w) { x = 0; y += line + gap; line = 0; }
                v.layout(getPaddingLeft() + x, getPaddingTop() + y, getPaddingLeft() + x + v.getMeasuredWidth(), getPaddingTop() + y + v.getMeasuredHeight());
                x += v.getMeasuredWidth() + gap; line = Math.max(line, v.getMeasuredHeight());
            }
        }
    }

    static String teller(Episode e) {
        for (String k : new String[]{"unputdownable", "thestarlightexpress", "montminny", "onefellswoop", "amv:62"})
            if (e.id.contains(k) && (!k.equals("amv:62") || e.id.equals(k))) return "Sean Hurley";
        return "Sherwin Sleeves";
    }
    static String besideOf(Episode e) { for (String[] b : BESIDE) if (b[0].equals(e.id)) return b[1]; return null; }
    static final class Arc { String name, label, note; boolean serial; final List<Episode> parts = new ArrayList<>(); }
    /** A section of the Episodes list, folded like an accordion; the open one is followed by its Win. */
    static final class Head { final String t; final List<Episode> eps; Head(String t, List<Episode> eps) { this.t = t; this.eps = eps; } }
    /** The open section's episodes: a short window of three (the one before, the one you're on, the one after) that scrolls through the rest. */
    static final class Win { final String t; final List<Episode> eps; final Episode focus; View view; final List<LinearLayout> rowViews = new ArrayList<>(); Win(String t, List<Episode> eps, Episode focus) { this.t = t; this.eps = eps; this.focus = focus; } }
    String rowSec;   // the fold a row is drawn in: its serial's name is left off the row's label there
    final String[] openSec = new String[2];   // per tab: the open section; null = the one you're listening in, "" = all folded
    Episode focusEp;                          // set when a notification asks to show one show
    List<Arc> arcs = new ArrayList<>();
    final java.util.Map<String, String> arcLabel = new java.util.HashMap<>();   // episode id -> "Stalwarts · 4 of 6"
    final Handler ui = new Handler(Looper.getMainLooper());
    List<Episode> all = new ArrayList<>(), episodes = new ArrayList<>(), specials = new ArrayList<>(), shown = new ArrayList<>();
    final List<Object> rows = new ArrayList<>();
    final List<TextView> tabViews = new ArrayList<>();
    int tab, shownDone, shownBusy;
    Images images;
    FrameLayout root, player;
    ListView list;
    boolean TV;   // on a television, driven by a remote
    boolean keptOn;
    BaseAdapter adapter;
    LinearLayout header, headerTabs, stickyTabs, mini, contCard;
    ImageView miniArt, bigArt, bgArt, headArt, contArt;
    TextView pScript, sTitle, pMusic, pWiki, pAuto, sPlay, sTime;

    /** The Autoplay switch: on (gold outline) carries on to the next show when one ends. */
    void markAuto() {
        boolean on = prefs().getBoolean("auto_next", true);
        pAuto.setText(on ? "Autoplay: On" : "Autoplay: Off");
        pAuto.setTextColor(on ? PILL_FG : DIM);
        pAuto.setBackground(outline(on ? ACCENT : LINE));
        pAuto.setContentDescription("Autoplay " + (on ? "on" : "off") + ": carry on to the next show. Tap to turn " + (on ? "off" : "on") + ".");
    }
    // the player scrolls as one page: the art shrinks away, a compact bar keeps the controls, the story and the wiki follow
    ScrollView pPage; LinearLayout pStick, pGuide, pCtl; ImageView pStickArt; TextView pStickTitle, pStickTime, pStickPlay;
    org.json.JSONObject guide; String guideFor = "";
    android.widget.ScrollView readScroll; android.animation.ObjectAnimator readGlide; String raDocFor = ""; int[] raParaStart = new int[0];
    final Object raPast = new android.text.style.ForegroundColorSpan(0xFF7A6F66), raNow = new android.text.style.ForegroundColorSpan(0xFFF7F2EC),
            raBg = new android.text.style.BackgroundColorSpan(0x38E8A33D), raNext = new android.text.style.ForegroundColorSpan(0xFFB3A89E);
    LinearLayout onAirCard, lostCard; String lostKey = "";
    LinearLayout readCard; TextView readText, readAt, pPremise, pPremiseK; String readKey = "";
    Episode pEp; TextView pMusicK;
    LinearLayout whereCard; TextView whereText, whereAt, whereWho; String whereFor = "";   // the show the player is showing: its buttons act on this even if the playback service has been stopped
    FrameLayout wiki;
    android.webkit.WebView wikiView;
    java.util.Map<String, List<String[]>> music;   // episode id -> [artist, song (may be null), wiki link]
    FrameLayout script;
    ListView sList;
    BaseAdapter sAdapter;
    String scriptFor = "";
    Fixer fixer;
    TextView sFoot, gapsChip;
    final List<Integer> sAt = new ArrayList<>();      // where each paragraph starts (seconds)
    final List<String> sText = new ArrayList<>();
    final List<int[]> sSpan = new ArrayList<>();      // each paragraph's first word start and last word end (ms; assets/scripts/<id>.sync)
    int sNow = -1;

    int pStart(int i) { return sSpan.isEmpty() ? sAt.get(i) * 1000 : sSpan.get(i)[0]; }
    int pEnd(int i) { int n = i + 1 < sAt.size() ? pStart(i + 1) : pStart(i) + 60000; return sSpan.isEmpty() ? n : Math.min(n, sSpan.get(i)[1]); }
    /** The paragraph started last by posMs (0 before the first). */
    int paraAt(int posMs) { int i = 0; while (i + 1 < sAt.size() && pStart(i + 1) <= posMs) i++; return i; }
    /** Between paragraphs: music, a pause, before the first word or after the last (0.4 s grace for the tail of a word). */
    boolean inGap(int i, int posMs) { return !sSpan.isEmpty() && (posMs < pStart(i) || posMs > pEnd(i) + 400); }   // no .sync: as before, always lit
    long sTouched;
    TextView hereLabel; Flow hereRow; String hereKey = "";
    TextView miniTitle, miniSub, miniPlay, contMore, contLabel, contTitle, contSub, headSub, pTitle, pSub, pDesc, pPlay, pAt, pLen, pSpeed, pDl, pNext;
    ProgressBar miniProg;
    SeekBar seek;
    boolean dragging, wasBusy, resumed;
    String shownKey = "";

    // ---- the bottom bar: one bar for the show and the wiki ----
    static final int LISTEN = 0, WIKI = 1, SEARCH = 2, WANDER = 3, MAP = 4;
    static final String[] BAR = {"Listen", "Wiki", "Search", "Wander", "Map"};
    static final String[] BAR_TAB = {"listen", "wiki", "search", "wander", "map"};   // the wiki's names for its sections (see tellApp() in index.html)
    static final int BAR_BG = 0xFF241E1A, PILL = 0xFF2E2416, PILL_FG = 0xFFF0B860;   // BAR_BG: the torn-paper nav's own colour
    LinearLayout bar;
    final List<LinearLayout> barItems = new ArrayList<>();
    int section = LISTEN;
    String wikiTab = "", wikiHash = "", pendingJs;
    final java.util.Map<String, String> lastHash = new java.util.HashMap<>();   // the page each wiki section was last on
    int wikiBase = -1;          // the wiki's history index where Back stops and leaves the wiki
    int playerReturn, returnSection;   // opened from the player (1) or the script (2): Back returns there
    boolean imeUp, miniShown;

    // the redesign's fonts (assets/fonts, from the wiki's own; make_ui_art.py). Fallbacks: the system's.
    static Typeface SERIF_R = Typeface.SERIF, SERIF_B = Typeface.create(Typeface.SERIF, Typeface.BOLD), SERIF_I = Typeface.create(Typeface.SERIF, Typeface.ITALIC),
            MONO_R = Typeface.MONOSPACE, MONO_B = Typeface.create(Typeface.MONOSPACE, Typeface.BOLD), TYPE_R = Typeface.MONOSPACE;
    static boolean fontsLoaded;
    static void loadFonts(android.content.res.AssetManager a) {
        if (fontsLoaded) return;
        fontsLoaded = true;
        try {
            SERIF_R = new Typeface.Builder(a, "fonts/Literata.ttf").setFontVariationSettings("'wght' 400").build();
            SERIF_B = new Typeface.Builder(a, "fonts/Literata.ttf").setFontVariationSettings("'wght' 700").build();
            SERIF_I = Typeface.createFromAsset(a, "fonts/Literata-Italic.ttf");
            MONO_R = Typeface.createFromAsset(a, "fonts/IBMPlexMono.ttf");
            MONO_B = Typeface.createFromAsset(a, "fonts/IBMPlexMono-Medium.ttf");
            TYPE_R = Typeface.createFromAsset(a, "fonts/SpecialElite.ttf");
        } catch (Exception ignored) {}
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        TV = ((android.app.UiModeManager) getSystemService(UI_MODE_SERVICE)).getCurrentModeType() == android.content.res.Configuration.UI_MODE_TYPE_TELEVISION;
        loadFonts(getAssets());
        images = new Images(this);
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        root = new FrameLayout(this);
        root.setBackgroundColor(BG);
        setContentView(root);
        // TV remote: a gold ring on whatever has focus (touch never shows it; Android hides focus in touch mode).
        android.graphics.drawable.GradientDrawable ring = new android.graphics.drawable.GradientDrawable();
        ring.setStroke(dp(4), FG);   // cream: shows on the gold buttons and the gold-edged cards too ring.setCornerRadius(dp(10));
        root.getViewTreeObserver().addOnGlobalFocusChangeListener((was, now) -> {
            if (was != null && was.getForeground() == ring) was.setForeground(null);
            if (now != null && !now.isInTouchMode() && now.getForeground() == null
                    && !(now instanceof android.webkit.WebView) && !(now instanceof ListView)) now.setForeground(ring);
        });
        // TV remote: the show's list stays laid out under the wiki and the script; it mustn't take the remote's focus from them
        root.getViewTreeObserver().addOnGlobalLayoutListener(() -> {
            int f = wiki != null && wiki.getVisibility() == View.VISIBLE || script != null && script.getVisibility() == View.VISIBLE
                    ? ViewGroup.FOCUS_BLOCK_DESCENDANTS : ViewGroup.FOCUS_AFTER_DESCENDANTS;
            if (list != null && list.getDescendantFocusability() != f) { list.setDescendantFocusability(f); list.setFocusable(f != ViewGroup.FOCUS_BLOCK_DESCENDANTS); }
        });
        buildList();
        buildMini();
        buildPlayer();
        buildScript();
        buildWiki();
        buildBar();
        fixer = new Fixer(this);
        getWindow().setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);   // typing in Fill the gaps
        setList(Episode.load(this));
        new Thread(() -> {   // anything new in the podcast feed
            List<Episode> fresh = new ArrayList<>(all);
            if (Episode.update(this, fresh)) ui.post(() -> setList(fresh));
        }).start();
        PlayerService.onChange = this::refresh;
        try { FeedCheck.schedule(this); } catch (Exception x) { android.util.Log.w("amv", "feed check not scheduled: " + x); }   // "new episode" notifications
        askNotify();
        prefs().edit().putBoolean("sound_off", false).apply();   // the Sound test's comparison switch is for the test only; never carry it into normal listening
        Updater.check(this, false);   // a newer release on GitHub? (at most every 20 hours)
        openFrom(getIntent());
    }

    /** TV remote: fast-forward / rewind skip 30 s / back 15 (as the earbuds), channel up / down change the show. */
    @Override public boolean dispatchKeyEvent(android.view.KeyEvent k) {
        if (TV && PlayerService.current != null) {
            int c = k.getKeyCode(), by = c == android.view.KeyEvent.KEYCODE_MEDIA_FAST_FORWARD ? 30 : c == android.view.KeyEvent.KEYCODE_MEDIA_REWIND ? -15 : 0,
                ch = c == android.view.KeyEvent.KEYCODE_CHANNEL_UP ? 1 : c == android.view.KeyEvent.KEYCODE_CHANNEL_DOWN ? -1 : 0;
            if (by != 0 || ch != 0) {
                if (k.getAction() == android.view.KeyEvent.ACTION_DOWN && k.getRepeatCount() == 0) svc(s -> { if (by != 0) s.seekBy(by); else s.skip(ch); });
                return true;
            }
        }
        return super.dispatchKeyEvent(k);
    }

    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); if (Updater.onStatus(this, i)) return; openFrom(i); }

    /** From a "new episode" notification: show that show in its tab. */
    void openFrom(Intent i) {
        String pl = i == null ? null : i.getStringExtra("play");   // Skyline Home's row: play this show (from where it was left)
        if (pl != null) { i.removeExtra("play"); ui.postDelayed(() -> { for (Episode e : all) if (e.id.equals(pl)) play(e, e.special ? specials : episodes); }, 300); return; }
        String id = i == null ? null : i.getStringExtra("episode");
        if (id == null) return;
        i.removeExtra("episode");
        ui.postDelayed(() -> {
            List<Episode> fresh = Episode.load(this);
            if (fresh.size() != all.size()) setList(fresh);
            for (Episode e : all) if (e.id.equals(id)) {   // open its section on it
                tab = homeTab(e);
                openSec[tab] = section(e);
                focusEp = e;
                rebuildRows();
                for (int r = 0; r < rows.size(); r++)
                    if (rows.get(r) instanceof Head && ((Head) rows.get(r)).t.equals(section(e))) list.setSelectionFromTop(r + list.getHeaderViewsCount(), dp(60));
            }
        }, 300);
    }

    @Override protected void onResume() { super.onResume(); Updater.resume(this); resumed = true; PlayerService.onChange = this::refresh; Downloads.resume(this); rebuildRows(); ui.post(poll); }
    @Override protected void onPause() { super.onPause(); resumed = false; ui.removeCallbacks(poll); }

    /** While anything is downloading, redraw the progress once a second. */
    final Runnable poll = new Runnable() { public void run() {
        boolean busy = Downloads.busy(MainActivity.this);
        if (busy || wasBusy) { rebuildRows(); }
        wasBusy = busy;
        if (resumed) ui.postDelayed(this, 1000);
    }};

    void setList(List<Episode> eps) {
        all = eps;
        Downloads.known = eps;
        arcs = new ArrayList<>();
        arcLabel.clear();
        for (String[] b : BESIDE) arcLabel.put(b[0], b[2]);
        for (String[] b : NOTES) arcLabel.put(b[0], b[1]);
        java.util.Map<String, Episode> byId = new java.util.HashMap<>();
        for (Episode e : eps) byId.put(e.id, e);
        for (String def : ARCS) {
            String[] f = def.split("\\|", -1);
            Arc a = new Arc();
            a.name = f[0]; a.label = f[1]; a.note = f[3]; a.serial = SERIALS.contains(a.name);
            for (String id : f[2].split(" ")) if (byId.containsKey(id)) a.parts.add(byId.get(id));
            if (a.parts.isEmpty()) continue;
            arcs.add(a);
            for (int i = 0; i < a.parts.size() && !a.label.isEmpty(); i++) {   // (no row label where a heading says it)
                String id = a.parts.get(i).id, l = a.label + " · " + (i + 1) + " of " + a.parts.size();
                arcLabel.put(id, arcLabel.containsKey(id) ? arcLabel.get(id) + "  ·  " + l : l);
            }
        }
        episodes.clear(); specials.clear();
        for (Episode e : eps) (e.special ? specials : episodes).add(e);
        java.util.Collections.sort(specials, (a, b) -> Boolean.compare(!"oldnumbers".equals(a.group), !"oldnumbers".equals(b.group)));   // stable: Old Numbers first
        int old = 0;
        for (Episode e : specials) if ("oldnumbers".equals(e.group)) old++;
        headSub.setText("Sherwin Sleeves  ·  " + episodes.size() + " episodes  ·  " + (specials.size() - old) + " specials" + (old > 0 ? "  ·  " + old + " Old Numbers" : ""));
        images.show(headArt, Episode.showArt, dp(420));
        rebuildRows();
    }

    /** The rows of the current tab, and the download counts shown above them. */
    void rebuildRows() {
        java.util.LinkedHashMap<String, List<Episode>> g = new java.util.LinkedHashMap<>();   // the folds, in order
        if (tab == 0 || tab == 1) for (Episode e : tab == 0 ? episodes : specials) {
            Arc a = serialOf(e);
            if (besideOf(e) != null) continue;   // placed after its episode below
            if (a == null) {
                List<Episode> l = g.computeIfAbsent(section(e), k -> new ArrayList<>());
                l.add(e);
                if (tab == 0) for (Episode x : specials) if (e.id.equals(besideOf(x))) l.add(x);
            }
            else if (homeTab(e) == tab && !g.containsKey(a.name)) g.put(a.name, new ArrayList<>(a.parts));   // the whole serial, in story order
        }
        List<Episode> one = g.remove("Stand-alone specials");   // the odds and ends go after the serials
        if (one != null) g.put("Stand-alone specials", one);
        List<Episode> src = new ArrayList<>();
        for (List<Episode> l : g.values()) src.addAll(l);
        shown = new ArrayList<>();
        shownDone = 0; shownBusy = 0;
        for (Episode e : src) {
            int st = Downloads.state(this, e);
            if (st == Downloads.DONE) shownDone++; else if (st != Downloads.NONE) shownBusy++;
            shown.add(e);
        }
        rows.clear();
        rows.add(TOOLS);
        if (tab == 0 || tab == 1) {
            String open = openSec[tab];
            if (open == null) for (java.util.Map.Entry<String, List<Episode>> x : g.entrySet()) if (focusIn(x.getValue(), false) != null) open = x.getKey();
            for (java.util.Map.Entry<String, List<Episode>> x : g.entrySet()) {
                rows.add(new Head(x.getKey(), x.getValue()));
                if (x.getKey().equals(open)) rows.add(new Win(x.getKey(), x.getValue(), focusIn(x.getValue(), true)));
            }
        } else rows.addAll(shown);
        updateTabs();
        adapter.notifyDataSetChanged();
        shownKey = "";
        refresh();
    }

    /** The episode a section opens on: one asked for, the one playing, Continue's, else (if `any`) the first not heard. */
    Episode focusIn(List<Episode> l, boolean any) {
        PlayerService s = PlayerService.current;
        Episode now = s == null ? null : s.now(), n = next();
        if (focusEp != null && l.contains(focusEp)) return focusEp;
        if (now != null) for (Episode e : l) if (e.id.equals(now.id)) return e;
        if (n != null && l.contains(n)) return n;
        if (!any) return null;
        for (Episode e : l) if (!heard(e)) return e;
        return l.get(l.size() - 1);
    }

    boolean isOpen(Head h) { int r = rows.indexOf(h); return r >= 0 && r + 1 < rows.size() && rows.get(r + 1) instanceof Win; }

    /** Fold the open section, or open this one (folding the other); the tapped heading stays under the finger. */
    void toggleSec(Head h, View v) {
        int top = v.getTop();
        openSec[tab] = isOpen(h) ? "" : h.t;
        focusEp = null;
        rebuildRows();
        int r = rows.indexOf(h);
        if (r >= 0) list.setSelectionFromTop(r + list.getHeaderViewsCount(), top);
    }

    View headView(Head h, View v) {
        boolean open = isOpen(h);
        FrameLayout w = v instanceof FrameLayout ? (FrameLayout) v : null;
        if (w == null) {
            w = new FrameLayout(this);
            LinearLayout c = new LinearLayout(this);
            c.setGravity(Gravity.CENTER_VERTICAL);
            c.setPadding(dp(18), dp(14), dp(14), dp(14));
            LinearLayout tx = column();
            TextView t = text(19, FG), sub = text(12, DIM);
            t.setTypeface(SERIF_B);
            sub.setPadding(0, dp(3), 0, 0);
            tx.addView(t); tx.addView(sub);
            ProgressBar pb = bar();
            LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(dp(120), dp(3));
            pl.topMargin = dp(8);
            tx.addView(pb, pl);
            c.addView(tx, new LinearLayout.LayoutParams(0, -2, 1));
            TextView dl = text(15, FG);   // the story's downloads: tap to download what's left, or remove them
            dl.setGravity(Gravity.CENTER);
            dl.setTypeface(Typeface.DEFAULT_BOLD);
            LinearLayout.LayoutParams dll = new LinearLayout.LayoutParams(dp(40), dp(40));
            dll.rightMargin = dp(4);
            c.addView(dl, dll);
            TextView chev = text(26, DIM);
            chev.setText("›");
            chev.setGravity(Gravity.CENTER);
            c.addView(chev, new LinearLayout.LayoutParams(dp(40), dp(40)));
            w.addView(c, new FrameLayout.LayoutParams(-1, -2));
        }
        final FrameLayout wf = w;
        LinearLayout c = (LinearLayout) w.getChildAt(0);
        LinearLayout tx = (LinearLayout) c.getChildAt(0);
        int heardN = 0, started = 0;
        for (Episode e : h.eps) if (heard(e)) heardN++; else if (savedPos(e) > 0) started++;
        ((TextView) tx.getChildAt(0)).setText(h.t);
        // the story you're listening in wears the accent: the show playing (or paused) now, else the one Continue offers
        PlayerService ps = PlayerService.current;
        Episode nowE = ps != null && ps.now() != null ? ps.now() : next();
        boolean here = false; for (Episode x : h.eps) if (nowE != null && x.id.equals(nowE.id)) here = true;
        ((TextView) tx.getChildAt(0)).setTextColor(here ? PILL_FG : FG);
        int n = h.eps.size();
        String what = n == 1 ? (tab == 0 ? " episode" : " show") : (tab == 0 ? " episodes" : " shows");
        int got = 0, busy = 0;
        for (Episode e : h.eps) { int st = Downloads.state(this, e); if (st == Downloads.DONE) got++; else if (st != Downloads.NONE) busy++; }
        ((TextView) tx.getChildAt(1)).setTextColor(here ? PILL_FG : DIM);
        ((TextView) tx.getChildAt(1)).setText((here ? "♫ listening  ·  " : "") + n + what + "  ·  " + (heardN == n ? "all heard ✓" : heardN + " heard") + (started > 0 ? "  ·  " + started + " started" : "")
                + (got == n ? "  ·  downloaded" : got > 0 ? "  ·  " + got + " downloaded" : "") + (busy > 0 ? "  ·  " + busy + " downloading" : ""));
        ((ProgressBar) tx.getChildAt(2)).setProgress(heardN * 1000 / Math.max(1, n));
        TextView dl = (TextView) c.getChildAt(1);
        dl.setText(got == n ? "✓" : busy > 0 ? "…" : "↓");
        dl.setTextColor(got == n ? ON_GOLD : got > 0 || busy > 0 ? ACCENT : FG);
        dl.setBackground(got == n ? round(ACCENT, dp(20)) : outline(got > 0 || busy > 0 ? ACCENT : LINE));
        dl.setContentDescription(got == n ? "All downloaded. Tap to remove." : "Download " + h.t);
        dl.setOnClickListener(x -> storyDownloads(h.t, h.eps));
        if (TV) dl.setFocusable(false);   // the remote goes row to row; the row opens the story
        TextView chev = (TextView) c.getChildAt(2);
        chev.setRotation(open ? 90 : 0);
        chev.setTextColor(open ? PILL_FG : DIM);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(CARD);
        float r = dp(18);
        bg.setCornerRadii(open ? new float[]{r, r, r, r, 0, 0, 0, 0} : new float[]{r, r, r, r, r, r, r, r});
        c.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), bg, null));
        w.setPadding(dp(12), dp(open ? 12 : 5), dp(12), open ? 0 : dp(5));
        c.setContentDescription(h.t + ", " + n + what + ", " + heardN + " heard. " + (open ? "Open. Tap to fold." : "Tap to open."));
        c.setOnClickListener(x -> toggleSec(h, wf));
        return w;
    }

    /** Three rows tall, centred on the focus (the one before above it, the one after below), scrolling through the whole section. */
    View winView(Win win) {
        if (win.view != null) {   // the same window again (a refresh): update the rows in place, keep where it's scrolled to
            LinearLayout col = (LinearLayout) ((ViewGroup) ((ViewGroup) win.view).getChildAt(0)).getChildAt(0);
            for (int i = 0; i < win.eps.size(); i++) bindWinRow(win, i, win.rowViews.get(i));
            return win.view;
        }
        FrameLayout w = new FrameLayout(this);
        w.setPadding(dp(12), 0, dp(12), dp(12));
        final int slop = android.view.ViewConfiguration.get(this).getScaledTouchSlop();
        ScrollView sv = new ScrollView(this) {
            float y0;
            @Override public boolean dispatchTouchEvent(android.view.MotionEvent ev) {   // scroll the window; at its ends, hand the drag back to the page
                int a = ev.getActionMasked();
                if (a == android.view.MotionEvent.ACTION_DOWN) { y0 = ev.getY(); getParent().requestDisallowInterceptTouchEvent(true); }
                else if (a == android.view.MotionEvent.ACTION_MOVE) {
                    float dy = ev.getY() - y0;
                    if (Math.abs(dy) > slop && !canScrollVertically(dy < 0 ? 1 : -1)) getParent().requestDisallowInterceptTouchEvent(false);
                }
                return super.dispatchTouchEvent(ev);
            }
        };
        sv.setVerticalFadingEdgeEnabled(true);
        sv.setFadingEdgeLength(dp(40));
        sv.setOverScrollMode(View.OVER_SCROLL_NEVER);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(CARD);
        float r = dp(18);
        bg.setCornerRadii(new float[]{0, 0, 0, 0, r, r, r, r});
        sv.setBackground(bg);
        sv.setClipToOutline(true);
        LinearLayout col = column();
        col.setPadding(0, 0, 0, dp(6));
        java.util.Map<Episode, Arc> starts = new java.util.HashMap<>();   // a chapter or short series told in a row here gets a marker where it begins
        for (Arc a : arcs) {
            int at = win.eps.indexOf(a.parts.get(0));
            if (a.serial || at < 0 || at + a.parts.size() > win.eps.size() || !win.eps.subList(at, at + a.parts.size()).equals(a.parts)) continue;
            starts.put(a.parts.get(0), a);
        }
        for (int i = 0; i < win.eps.size(); i++) {
            Arc a = starts.get(win.eps.get(i));
            if (a != null) col.addView(marker(a), new LinearLayout.LayoutParams(-1, -2));
            LinearLayout row = (LinearLayout) row(win.eps.get(i), null);
            bindWinRow(win, i, row);
            win.rowViews.add(row);
            col.addView(row, new LinearLayout.LayoutParams(-1, -2));
            if (win.eps.get(i).id.equals("amv:37") && doorOpensAt() > 0) col.addView(doorRow(), new LinearLayout.LayoutParams(-1, -2));
        }
        sv.addView(col);
        // measured now, so the window opens at its height with no jump: three rows, starting at the one before the focus
        int width = (list.getWidth() > 0 ? list.getWidth() : getResources().getDisplayMetrics().widthPixels) - dp(24);
        col.measure(View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY), View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED));
        int n = win.eps.size(), f = Math.max(0, win.eps.indexOf(win.focus));
        int first = Math.max(0, Math.min(f - 1, n - 3)), last = Math.min(n, first + 3);
        int y = 0, top = -1;   // from the first row (or the marker just above it) to the end of the third
        for (int c = 0; c < col.getChildCount(); c++) {
            View ch = col.getChildAt(c);
            int ri = win.rowViews.indexOf(ch);
            if (top < 0 && (ri == first || ri < 0 && win.rowViews.indexOf(col.getChildAt(c + 1)) == first)) top = y;
            y += ch.getMeasuredHeight();
            if (ri == last - 1) break;
        }
        w.addView(sv, new FrameLayout.LayoutParams(-1, n > 3 ? y - top + (last == n ? dp(6) : 0) : -2));
        final int scrollTo = top;
        sv.post(() -> sv.scrollTo(0, scrollTo));
        w.setAlpha(0f);
        w.animate().alpha(1f).setDuration(220).start();
        return win.view = w;
    }

    /** "CHAPTER · Barrel-Bain" (or "A STORY IN 6 PARTS · The Stalwarts") and its note, where it begins in the list. */
    /** AMV 38, as a door: locked for a week after AMV 37, then open onto Chapter 30. */
    View doorRow() {
        boolean open = System.currentTimeMillis() >= doorOpensAt();
        int left = doorDaysLeft();
        LinearLayout r = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL);
        r.setPadding(dp(16), dp(10), dp(14), dp(10));
        View door = new View(this) {   // a little arched cell door, studs and a lit keyhole
            final android.graphics.Paint pt = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
            @Override protected void onDraw(android.graphics.Canvas c) {
                float w = getWidth(), h = getHeight(), dw = w * .62f, x0 = (w - dw) / 2;
                pt.setColor(0xFF2A2420); c.drawRoundRect(0, 0, w, h, dp(10), dp(10), pt);
                if (open) { pt.setShader(new android.graphics.RadialGradient(w / 2, h * .62f, h * .6f, 0xFFFFF3C8, 0xFF7A4A1C, android.graphics.Shader.TileMode.CLAMP));
                    android.graphics.Path a = new android.graphics.Path(); a.addRoundRect(x0, h * .12f, x0 + dw, h * .94f, new float[]{dw / 2, dw / 2, dw / 2, dw / 2, 4, 4, 4, 4}, android.graphics.Path.Direction.CW); c.drawPath(a, pt); pt.setShader(null); }
                pt.setColor(0xFF5C3C27);
                android.graphics.Path d = new android.graphics.Path();
                float dx = open ? dw * .18f : dw;   // open: the door swung back to a sliver at its hinge
                d.addRoundRect(x0, h * .12f, x0 + dx, h * .94f, new float[]{dw / 2, dw / 2, open ? 4 : dw / 2, open ? 4 : dw / 2, 4, 4, 4, 4}, android.graphics.Path.Direction.CW);
                c.drawPath(d, pt);
                if (!open) {
                    pt.setColor(0xFF8A7A62); for (int i = 0; i < 3; i++) { c.drawCircle(x0 + dw * .22f, h * (.35f + i * .2f), dp(1.6f), pt); c.drawCircle(x0 + dw * .78f, h * (.35f + i * .2f), dp(1.6f), pt); }
                    pt.setColor(0xFFF6D98A); c.drawRoundRect(x0 + dw * .64f, h * .55f, x0 + dw * .72f, h * .66f, 3, 3, pt);
                }
            }
        };
        r.addView(door, new LinearLayout.LayoutParams(dp(64), dp(64)));
        LinearLayout tx = column();
        tx.setPadding(dp(14), 0, 0, 0);
        TextView t = text(16, open ? PILL_FG : FG);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setText("AMV 38: Chapter 30");
        TextView sub = text(13, DIM);
        sub.setText(open ? "The door gave way. Read Chapter 30  \u203a" : "A bit too heavy to open, or even perhaps locked  \u00b7  " + left + (left == 1 ? " day" : " days"));
        tx.addView(t); tx.addView(sub);
        r.addView(tx, new LinearLayout.LayoutParams(0, -2, 1));
        r.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), null, round(Color.WHITE, dp(12))));
        r.setContentDescription(open ? "AMV 38, Chapter 30. The door is open. Opens Chapter 30." : "AMV 38, Chapter 30. A locked door, " + left + " days to go.");
        r.setOnClickListener(v -> openWiki("chapter30"));
        return r;
    }

    View marker(Arc a) {
        LinearLayout m = column();
        m.setPadding(dp(18), dp(16), dp(18), dp(4));
        boolean chapter = a.name.contains("chapter)");
        TextView k = text(11, ACCENT), t = text(17, FG);
        k.setTypeface(MONO_B);
        k.setLetterSpacing(0.12f);
        k.setText(chapter ? "CHAPTER" : "A STORY IN " + a.parts.size() + " PARTS");
        t.setTypeface(SERIF_B);
        t.setText(a.name.replaceAll(" \\(a (First|Second) Account chapter\\)", ""));
        t.setPadding(0, dp(2), 0, 0);
        m.addView(k); m.addView(t);
        String note = a.note.replaceAll("\\s*\\((radioghost|from the episodes)[^)]*\\)\\s*$", "").replace(" A chapter of the First Account, from the episodes themselves.", "").replace(" The First Account's last chapter, from the episodes themselves.", "").trim();
        if (!note.isEmpty()) {
            TextView d = text(13, DIM);
            d.setTypeface(SERIF_I);
            d.setText(note);
            d.setPadding(0, dp(3), 0, 0);
            m.addView(d);
        }
        m.setContentDescription((chapter ? "Chapter: " : "A story in " + a.parts.size() + " parts: ") + t.getText() + ". " + note);
        return m;
    }

    void bindWinRow(Win win, int i, LinearLayout row) {
        Episode e = win.eps.get(i);
        rowSec = win.t;
        row(e, row);
        rowSec = null;
        GradientDrawable hi = new GradientDrawable();   // the focus sits on a faint lift, so the eye lands on it
        hi.setColor(e == win.focus ? 0x12FFFFFF : 0);
        hi.setCornerRadius(dp(14));
        row.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), new android.graphics.drawable.InsetDrawable(hi, dp(6), dp(2), dp(6), dp(2)), null));
        row.setOnClickListener(v -> play(e, shown));
        row.setOnLongClickListener(v -> { v.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS); sheet(e, shown); return true; });
    }

    /** The fold an episode sits in: its serial, else Sean's grouping (the Second Account is mostly stand-alone stories). */
    String section(Episode e) {
        Arc a = serialOf(e);
        if (a != null) return a.name;
        String b = besideOf(e);
        if (b != null) for (Episode x : all) if (x.id.equals(b)) return section(x);
        if (e.special) return "Stand-alone specials";
        return e.n <= 3 ? "Before the First Account" : e.n <= 48 ? "The Second Account" : "Later episodes"; }
    Arc serialOf(Episode e) { for (Arc a : arcs) if (a.serial && a.parts.contains(e)) return a; return null; }
    /** Episodes or Specials: a serial lives where its first part does. */
    int homeTab(Episode e) { if (besideOf(e) != null) return 0; Arc a = serialOf(e); return (a == null ? e : a.parts.get(0)).special ? 1 : 0; }

    void setTab(int t) {
        if (t == tab) return;
        tab = t;
        rebuildRows();
        if (stickyTabs.getVisibility() == View.VISIBLE) list.setSelectionFromTop(1, stickyTabs.getHeight());   // keep the tabs where the finger is
    }

    // ---- the show's page ----
    void buildList() {
        list = new ListView(this);
        list.setDivider(null); list.setItemsCanFocus(true);   // TV remote: focus the rows' own buttons
        list.setSelector(pressedOnly());
        list.setPadding(0, 0, 0, dp(100));
        list.setClipToPadding(false);
        header = column();
        FrameLayout top = new FrameLayout(this);
        headArt = new ImageView(this) {   // fills the width and keeps the top (the wood banner), cropping from the bottom
            @Override protected boolean setFrame(int l, int t, int r, int bo) {
                android.graphics.drawable.Drawable d = getDrawable();
                if (d != null && d.getIntrinsicWidth() > 0) {
                    float vw = r - l, vh = bo - t;   // wide and short (a phone on its side): the whole cover at full height, centred, not just its banner
                    float sc = vw / vh > 1.6f ? vh / d.getIntrinsicHeight() : Math.max(vw / d.getIntrinsicWidth(), vh / d.getIntrinsicHeight());
                    android.graphics.Matrix mx = new android.graphics.Matrix(); mx.setScale(sc, sc);
                    mx.postTranslate(((r - l) - d.getIntrinsicWidth() * sc) / 2f, 0);
                    setImageMatrix(mx);
                }
                return super.setFrame(l, t, r, bo);
            }
            @Override public void setImageDrawable(android.graphics.drawable.Drawable d) { super.setImageDrawable(d); requestLayout(); }
        };
        headArt.setScaleType(ImageView.ScaleType.MATRIX);
        top.addView(headArt, new FrameLayout.LayoutParams(-1, -1));
        View shade = new View(this);
        shade.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0x00000000, 0x66000000, BG}));
        top.addView(shade, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout over = column();
        over.setPadding(dp(20), 0, dp(20), dp(6));
        TextView t = text(32, 0xFFF0C27A);   // gold, as the redesign's Listen screen
        t.setTypeface(SERIF_B); t.setIncludeFontPadding(false); t.setLineSpacing(0, 0.92f);
        t.setText("Atoms, Motion\n& the Void");
        t.setShadowLayer(dp(8), 0, dp(2), 0xAA000000);
        over.addView(t);
        headSub = text(14, DIM);
        over.addView(headSub);
        top.addView(over, new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM));
        int w = getResources().getDisplayMetrics().widthPixels;   // (the wiki is in the bottom bar now)
        gapsChip = text(14, Color.WHITE);
        gapsChip.setTypeface(Typeface.DEFAULT_BOLD);
        gapsChip.setPadding(dp(14), dp(8), dp(14), dp(8));
        gapsChip.setBackground(round(0x99000000, dp(18)));
        gapsChip.setContentDescription("Fill the gaps: help with the spots in the scripts nobody could make out");
        gapsChip.setOnClickListener(v -> fixer.show(null));
        FrameLayout.LayoutParams gl = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.END);
        gl.setMargins(0, 0, dp(16), dp(64));   // beside the title, clear of the logo
        top.addView(gapsChip, gl);
        header.addView(top, new LinearLayout.LayoutParams(-1, Math.min(w, Math.max(dp(260), (int) (getResources().getDisplayMetrics().heightPixels * 0.42)))));

        // Continue card: the obvious next thing to listen to
        contCard = new LinearLayout(this);
        contCard.setGravity(Gravity.CENTER_VERTICAL);
        contCard.setBackground(Theme.framed(this));   // a hero card: dark paper, gold rule and corners
        contCard.setPadding(dp(18), dp(18), dp(18), dp(18));
        contArt = art(dp(8));
        contCard.addView(contArt, new LinearLayout.LayoutParams(dp(60), dp(60)));
        LinearLayout ct = column();
        ct.setPadding(dp(14), 0, dp(8), 0);
        contLabel = text(11, ACCENT);
        contLabel.setTypeface(MONO_B);
        contLabel.setLetterSpacing(0.12f);
        contTitle = text(16, FG);
        contTitle.setTypeface(Typeface.DEFAULT_BOLD);
        oneLine(contTitle);
        contSub = text(13, DIM);
        oneLine(contSub);
        ct.addView(contLabel); ct.addView(contTitle); ct.addView(contSub);
        contMore = text(13, FG);   // "3 unfinished ›": every show you started, each one clearable back to the start
        contMore.setTypeface(Typeface.DEFAULT_BOLD);
        contMore.setPadding(0, dp(8), dp(12), dp(4));
        contMore.setOnClickListener(v -> unfinishedSheet());
        ct.addView(contMore);
        contCard.addView(ct, new LinearLayout.LayoutParams(0, -2, 1));
        TextView go = text(20, ON_GOLD);
        go.setText("▶");
        go.setGravity(Gravity.CENTER);
        go.setBackground(round(ACCENT, dp(26)));
        contCard.addView(go, new LinearLayout.LayoutParams(dp(52), dp(52)));
        contCard.setOnClickListener(v -> { Episode e = next(); if (e != null) play(e, e.special ? specials : episodes); });
        contCard.setOnLongClickListener(v -> { Episode e = next(); if (e == null) return false; v.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS); sheet(e, e.special ? specials : episodes); return true; });
        LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-1, -2);
        cl.setMargins(dp(16), dp(10), dp(16), dp(6));
        header.addView(contCard, cl);
        onAirCard = buildOnAir();
        LinearLayout.LayoutParams ol = new LinearLayout.LayoutParams(-1, -2);
        ol.setMargins(dp(16), dp(10), dp(16), dp(6));
        header.addView(onAirCard, ol);
        lostCard = column();
        LinearLayout.LayoutParams ll = new LinearLayout.LayoutParams(-1, -2);
        ll.setMargins(dp(16), dp(10), dp(16), dp(6));
        header.addView(lostCard, ll);

        headerTabs = tabs();
        header.addView(headerTabs);
        list.addHeaderView(header, null, false);
        TextView ver = text(13, DIM);   // the version, and a way to check for updates (long-press: automatic checks on/off)
        ver.setGravity(Gravity.CENTER);
        ver.setPadding(dp(16), dp(28), dp(16), dp(20));
        ver.setText("Version " + Updater.installedName(this) + "  ·  Check for updates");
        ver.setContentDescription("Version " + Updater.installedName(this) + ". Check for updates.");
        ver.setOnClickListener(v -> Updater.check(this, true));
        ver.setOnLongClickListener(v -> { boolean on = !Updater.auto(this); Updater.prefs(this).edit().putBoolean("auto", on).apply();
            android.widget.Toast.makeText(this, on ? "Automatic update checks on" : "Automatic update checks off", android.widget.Toast.LENGTH_SHORT).show(); return true; });
        LinearLayout foot = column();   // under the list: Sean's own sites, then the version
        foot.setGravity(Gravity.CENTER_HORIZONTAL);
        foot.setPadding(0, dp(24), 0, 0);
        LinearLayout sites = new LinearLayout(this);
        sites.setGravity(Gravity.CENTER);
        String[][] links = {{"atomsmotion.com", "http://www.atomsmotion.com/"}, {"radioghost.com", "https://radioghost.com/"}};
        for (String[] l : links) {
            TextView lk = text(13, PILL_FG);
            lk.setTypeface(Typeface.DEFAULT_BOLD);
            lk.setText(l[0] + " ↗");
            lk.setPadding(dp(14), dp(8), dp(14), dp(8));
            lk.setBackground(outline(LINE));
            lk.setContentDescription("Open " + l[0] + " in the browser");
            lk.setOnClickListener(v -> { try { startActivity(new Intent(Intent.ACTION_VIEW, android.net.Uri.parse(l[1]))); } catch (Exception ignored) {} });
            LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(-2, -2);
            tl.setMargins(dp(5), 0, dp(5), 0);
            sites.addView(lk, tl);
        }
        TextView by = text(12, DIM);
        by.setText("The show and its world belong to Sean Hurley.");
        by.setPadding(dp(16), 0, dp(16), dp(10));
        by.setGravity(Gravity.CENTER);
        foot.addView(by, new LinearLayout.LayoutParams(-1, -2));
        foot.addView(sites);
        ver.setPadding(dp(16), dp(18), dp(16), dp(20));
        foot.addView(ver, new LinearLayout.LayoutParams(-1, -2));
        list.addFooterView(foot, null, false);

        adapter = new BaseAdapter() {
            public int getCount() { return rows.size(); }
            public Object getItem(int i) { return rows.get(i); }
            public long getItemId(int i) { return i; }
            @Override public int getViewTypeCount() { return 5; }
            @Override public int getItemViewType(int i) { Object o = rows.get(i); return o == TOOLS ? 0 : o instanceof Episode ? 1 : o instanceof Head ? 4 : o instanceof Win ? android.widget.AdapterView.ITEM_VIEW_TYPE_IGNORE : 2; }
            @Override public boolean isEnabled(int i) { return rows.get(i) instanceof Episode; }
            public View getView(int i, View v, ViewGroup p) {
                Object o = rows.get(i);
                if (o == TOOLS) return tools(v instanceof LinearLayout ? (LinearLayout) v : null);
                if (o instanceof Episode) return row((Episode) o, v instanceof LinearLayout ? (LinearLayout) v : null);
                if (o instanceof Head) return headView((Head) o, v);
                if (o instanceof Win) return winView((Win) o);
                TextView s = v instanceof TextView ? (TextView) v : text(15, DIM);
                s.setText((String) o);
                s.setGravity(Gravity.CENTER);
                s.setLineSpacing(0, 1.2f);
                s.setPadding(dp(36), dp(48), dp(36), dp(48));
                return s;
            }
        };
        list.setAdapter(adapter);
        list.setOnItemClickListener((p, v, pos, id) -> {
            int i = pos - list.getHeaderViewsCount();
            if (i >= 0 && i < rows.size() && rows.get(i) instanceof Episode) play((Episode) rows.get(i), shown);
        });
        list.setOnItemLongClickListener((p, v, pos, id) -> {
            int i = pos - list.getHeaderViewsCount();
            if (i < 0 || i >= rows.size() || !(rows.get(i) instanceof Episode)) return false;
            v.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS);
            sheet((Episode) rows.get(i), shown);
            return true;
        });
        root.addView(list, new FrameLayout.LayoutParams(-1, -1));

        // the same tabs, pinned to the top once the page scrolls past them
        stickyTabs = tabs();
        stickyTabs.setBackgroundColor(BG);
        stickyTabs.setElevation(dp(4));
        stickyTabs.setVisibility(View.GONE);
        stickyTabs.setDescendantFocusability(ViewGroup.FOCUS_BLOCK_DESCENDANTS);   // a copy for fingers; the remote uses the tabs in the list
        root.addView(stickyTabs, new FrameLayout.LayoutParams(-1, -2, Gravity.TOP));
        list.setOnScrollListener(new AbsListView.OnScrollListener() {
            public void onScrollStateChanged(AbsListView v, int s) {}
            public void onScroll(AbsListView v, int first, int n, int total) {
                boolean pin = first > 0 || header.getTop() + headerTabs.getTop() < 0;
                stickyTabs.setVisibility(pin ? View.VISIBLE : View.GONE);
            }
        });
    }

    /** Episodes / Specials, as one segmented control. */
    LinearLayout tabs() {
        LinearLayout wrap = new LinearLayout(this);
        wrap.setPadding(dp(16), dp(8), dp(16), dp(8));
        LinearLayout seg = new LinearLayout(this);
        seg.setBackground(round(CARD, dp(22)));
        seg.setPadding(dp(4), dp(4), dp(4), dp(4));
        seg.setBaselineAligned(false);   // a label shrunk to fit stays centred, not dropped to its neighbours' baseline
        for (int i = 0; i < TABS.length; i++) {
            final int k = i;
            TextView t = text(13, FG);
            t.setGravity(Gravity.CENTER);
            t.setTypeface(Typeface.DEFAULT_BOLD);
            t.setPadding(dp(4), dp(9), dp(4), dp(9));
            fit(t, 9, 13);
            t.setOnClickListener(v -> setTab(k));
            seg.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
            tabViews.add(t);
        }
        wrap.addView(seg, new LinearLayout.LayoutParams(-1, -2));
        return wrap;
    }

    void updateTabs() {
        for (int i = 0; i < tabViews.size(); i++) {
            TextView t = tabViews.get(i);
            int k = i % TABS.length;
            t.setText(TABS[k]);   // (the counts are in the line under the tabs)
            t.setTextColor(k == tab ? ON_GOLD : DIM);
            t.setBackground(k == tab ? round(ACCENT, dp(18)) : null);
        }
    }


    /** Under the tabs: what's here (and on the Downloaded tab, Delete all). */
    View tools(LinearLayout r) {
        if (r == null) {
            r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            r.setPadding(dp(20), dp(4), dp(16), dp(6));
            TextView info = text(13, DIM);
            r.addView(info, new LinearLayout.LayoutParams(0, -2, 1));
            TextView b = text(13, FG);
            b.setTypeface(Typeface.DEFAULT_BOLD);
            b.setPadding(dp(14), dp(8), dp(14), dp(8));
            r.addView(b);
        }
        TextView info = (TextView) r.getChildAt(0), b = (TextView) r.getChildAt(1);
        String what = tab == 0 ? "episodes" : "specials";
        b.setOnClickListener(null);
        b.setEnabled(true);
        int sp = 0; for (Episode e : shown) if (e.special) sp++;   // (a special filed beside its episode, like Captain Atomic, is counted as a special)
        info.setText((tab == 0 && sp > 0 ? (shown.size() - sp) + " episodes + " + sp + (sp == 1 ? " special" : " specials") : shown.size() + " " + what)
                + (shownDone > 0 ? "  ·  " + shownDone + " downloaded" : "") + (shownBusy > 0 ? "  ·  " + shownBusy + " downloading" : ""));
        // downloads live on the shows themselves (a check on the art, a button on each story's heading); this is the storage
        boolean any = false; for (Episode e : all) if (Downloads.state(this, e) != Downloads.NONE) { any = true; break; }
        b.setText("Downloads");
        b.setTextColor(FG);
        b.setBackground(outline(LINE));
        b.setVisibility(any ? View.VISIBLE : View.GONE);
        b.setOnClickListener(v -> downloadsSheet());
        return r;
    }

    View row(Episode e, LinearLayout r) {
        if (r == null) {
            r = new LinearLayout(this);
            r.setGravity(Gravity.CENTER_VERTICAL);
            r.setPadding(dp(16), dp(10), dp(14), dp(10));
            FrameLayout artBox = new FrameLayout(this);   // the art, with the download state as a small badge in its corner
            artBox.addView(art(dp(10)), new FrameLayout.LayoutParams(-1, -1));
            TextView badge = text(10, Color.WHITE);
            badge.setGravity(Gravity.CENTER);
            badge.setTypeface(Typeface.DEFAULT_BOLD);
            badge.setElevation(dp(2));
            FrameLayout.LayoutParams bl = new FrameLayout.LayoutParams(dp(24), dp(24), Gravity.BOTTOM | Gravity.END);
            bl.setMargins(0, 0, dp(3), dp(3));
            artBox.addView(badge, bl);
            r.addView(artBox, new LinearLayout.LayoutParams(dp(68), dp(68)));
            LinearLayout tx = column();
            tx.setPadding(dp(14), 0, dp(4), 0);
            TextView t = text(16, FG), meta = text(12, ACCENT), d = text(13, DIM);
            t.setTypeface(Typeface.DEFAULT_BOLD);
            t.setMaxLines(2);
            t.setEllipsize(TextUtils.TruncateAt.END);
            meta.setPadding(0, dp(2), 0, 0);
            d.setMaxLines(2);
            d.setEllipsize(TextUtils.TruncateAt.END);
            d.setPadding(0, dp(3), 0, 0);
            tx.addView(t); tx.addView(meta); tx.addView(d);
            ProgressBar pb = bar();
            LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(-1, dp(3));
            pl.topMargin = dp(6);
            tx.addView(pb, pl);
            r.addView(tx, new LinearLayout.LayoutParams(0, -2, 1));
            TextView play = text(16, FG);
            play.setGravity(Gravity.CENTER);
            LinearLayout.LayoutParams ppl = new LinearLayout.LayoutParams(dp(44), dp(44));
            ppl.leftMargin = dp(4);
            r.addView(play, ppl);
        }
        PlayerService s = PlayerService.current;
        boolean heard = heard(e), now = s != null && s.now() != null && s.now().id.equals(e.id), on = now && s.playing();
        int at = savedPos(e) / 1000, st = Downloads.state(this, e);
        FrameLayout artBox = (FrameLayout) r.getChildAt(0);
        images.show((ImageView) artBox.getChildAt(0), e.art, dp(68));
        badge((TextView) artBox.getChildAt(1), st);
        LinearLayout tx = (LinearLayout) r.getChildAt(1);
        TextView t = (TextView) tx.getChildAt(0), meta = (TextView) tx.getChildAt(1), d = (TextView) tx.getChildAt(2);
        ProgressBar pb = (ProgressBar) tx.getChildAt(3);
        t.setText((heard ? "\u2713  " : "") + e.label());
        t.setTextColor(now ? ACCENT : heard ? DIM : FG);
        List<String> m = new ArrayList<>();
        if (e.dur > 0) m.add(Episode.clock(e.dur));
        if (arcLabel.containsKey(e.id)) {
            String al = arcLabel.get(e.id);
            Arc sa = rowSec == null ? null : serialOf(e);
            if (sa != null && sa.name.equals(rowSec) && !sa.label.isEmpty()) al = al.replace(sa.label + " \u00b7 ", "Part ");
            m.add(al);
        }
        if (now) m.add(on ? "playing" : "paused");
        else if (at > 0) m.add(e.dur > 0 ? Episode.clock(Math.max(0, e.dur - at)) + " left" : "stopped at " + Episode.clock(at));
        else if (heard) m.add("played");
        meta.setText(TextUtils.join("  \u00b7  ", m));
        meta.setVisibility(m.isEmpty() ? View.GONE : View.VISIBLE);
        d.setText(e.desc.replaceAll("(?i)\\s*(with )?music by:?[\\s\\S]*$", ""));
        boolean part = !heard && at > 0 && e.dur > 0;
        pb.setVisibility(part ? View.VISIBLE : View.GONE);
        pb.setProgress(part ? at * 1000 / e.dur : 0);
        TextView play = (TextView) r.getChildAt(2);   // plays right here (the mini player takes over); the row itself opens the full player
        play.setText(on ? "\u275a\u275a" : "\u25b6");
        play.setTextSize(on ? 13 : 15);
        play.setTextColor(now ? ON_GOLD : FG);
        play.setBackground(now ? round(ACCENT, dp(22)) : outline(LINE));
        play.setContentDescription((on ? "Pause " : "Play ") + e.label());
        play.setOnClickListener(v -> { if (now) svc(PlayerService::toggle); else play(e, shown, false); });
        return r;
    }

    /** Download state on the art: \u2713 downloaded, 42 while downloading, nothing otherwise. */
    void badge(TextView b, int st) {
        if (st == Downloads.NONE) { b.setVisibility(View.GONE); return; }
        b.setVisibility(View.VISIBLE);
        boolean done = st == Downloads.DONE;
        b.setText(done ? "\u2713" : String.valueOf(st));
        b.setTextColor(done ? ON_GOLD : FG);
        b.setTextSize(done ? 12 : 9);
        GradientDrawable g = round(done ? ACCENT : 0xE6141110, dp(12));
        if (!done) g.setStroke(dp(1.5f), ACCENT);
        b.setBackground(g);
        b.setContentDescription(done ? "Downloaded" : "Downloading " + st + " percent");
    }

    /** Where to pick a story up: a part left halfway, else the first one not heard, else the start. */
    Episode arcNext(Arc a) {
        for (Episode e : a.parts) if (!heard(e) && savedPos(e) > 0) return e;
        for (Episode e : a.parts) if (!heard(e)) return e;
        return a.parts.get(0);
    }

    /** ↓ (download), 42% (tap to stop), ✓ (downloaded, tap to delete). */
    void dlButton(TextView b, Episode e, int st, boolean wide) {
        if (st == Downloads.DONE) {
            b.setText(wide ? "✓  Downloaded" : "✓");
            b.setTextColor(wide ? FG : ON_GOLD);
            b.setBackground(wide ? round(0x33E8A33D, dp(18)) : round(ACCENT, dp(22)));
            b.setContentDescription("Downloaded - tap to delete");
        } else if (st != Downloads.NONE) {
            b.setText(wide ? "Downloading " + st + "%" : st + "%");
            b.setTextSize(wide ? 14 : 11);
            b.setTextColor(ACCENT);
            b.setBackground(wide ? round(CARD, dp(18)) : outline(ACCENT));
            b.setContentDescription("Downloading - tap to stop");
        } else {
            b.setText(wide ? "↓  Download" : "↓");
            b.setTextColor(FG);
            b.setBackground(wide ? round(CARD, dp(18)) : outline(LINE));
            b.setContentDescription("Download for offline listening");
        }
        if (st == Downloads.NONE || st == Downloads.DONE) b.setTextSize(wide ? 14 : 17);
        b.setOnClickListener(v -> dlTap(e));
        if (TV && !wide) b.setFocusable(false);   // the remote goes row to row (the player keeps its Download button)
    }

    void dlTap(Episode e) {
        int st = Downloads.state(this, e);
        if (st == Downloads.NONE) { askNotify(); Downloads.start(this, e); toast("Downloading “" + e.title + "”"); rebuildRows(); }
        else if (st == Downloads.DONE) {
            java.io.File f = Downloads.local(this, e);
            ask("Delete download?", "“" + e.label() + "” (" + Downloads.size(f == null ? 0 : f.length()) + ") will stream from the internet again.", "Delete",
                    () -> { Downloads.delete(this, e); rebuildRows(); });
        } else ask("Stop downloading?", e.label(), "Stop", () -> { Downloads.delete(this, e); rebuildRows(); });
    }

    // ---- mini player ----
    void buildMini() {
        LinearLayout card = column();
        card.setBackground(round(0xFF2B2420, dp(14)));
        card.setElevation(dp(8));
        card.setClipToOutline(true);
        mini = new LinearLayout(this);
        mini.setGravity(Gravity.CENTER_VERTICAL);
        mini.setPadding(dp(8), dp(8), dp(4), dp(8));
        miniArt = art(dp(8));
        mini.addView(miniArt, new LinearLayout.LayoutParams(dp(46), dp(46)));
        LinearLayout mt = column();
        mt.setPadding(dp(12), 0, dp(4), 0);
        miniTitle = text(15, FG);
        miniTitle.setTypeface(Typeface.DEFAULT_BOLD);
        oneLine(miniTitle);
        miniSub = text(12, DIM);
        oneLine(miniSub);
        mt.addView(miniTitle); mt.addView(miniSub);
        mini.addView(mt, new LinearLayout.LayoutParams(0, -2, 1));
        miniPlay = button("▶", 24, v -> svc(PlayerService::toggle));
        mini.addView(miniPlay, new LinearLayout.LayoutParams(dp(52), dp(52)));
        mini.addView(button("⏭", 22, v -> svc(s -> s.skip(1))), new LinearLayout.LayoutParams(dp(48), dp(52)));
        card.addView(mini);
        miniProg = bar();
        card.addView(miniProg, new LinearLayout.LayoutParams(-1, dp(3)));
        card.setOnClickListener(v -> openPlayer());
        mini.setOnClickListener(v -> openPlayer());
        FrameLayout.LayoutParams ml = new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM);
        ml.setMargins(dp(10), 0, dp(10), dp(10));
        card.setVisibility(View.GONE);
        root.addView(card, ml);
        mini.setTag(card);
    }

    View miniCard() { return (View) mini.getTag(); }

    // ---- full player ----
    void buildPlayer() {
        player = new FrameLayout(this);
        player.setBackgroundColor(BG);
        player.setClickable(true); player.setFocusable(false);
        bgArt = new ImageView(this);   // the art again, blurred, behind everything
        bgArt.setScaleType(ImageView.ScaleType.CENTER_CROP);
        bgArt.setAlpha(0.55f);
        if (android.os.Build.VERSION.SDK_INT >= 31)
            bgArt.setRenderEffect(android.graphics.RenderEffect.createBlurEffect(dp(40), dp(40), android.graphics.Shader.TileMode.CLAMP));
        player.addView(bgArt, new FrameLayout.LayoutParams(-1, -1));
        View shade = new View(this);
        shade.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{0x660F1114, 0xCC0F1114, BG, BG}));
        player.addView(shade, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout c = column();
        c.setPadding(dp(24), dp(8), dp(24), dp(12));
        player.addView(c, new FrameLayout.LayoutParams(-1, -1));

        LinearLayout bar = new LinearLayout(this);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        TextView down = button("⌄", 36, v -> closePlayer());
        down.setPadding(0, 0, 0, 0);
        down.setIncludeFontPadding(false);
        down.setContentDescription("Close player");
        bar.addView(down, new LinearLayout.LayoutParams(dp(48), -2));
        TextView np = text(11, DIM);
        np.setText("NOW PLAYING");
        np.setLetterSpacing(0.18f);
        np.setTypeface(MONO_B);
        np.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        np.setPadding(dp(6), 0, 0, 0);
        final int[] taps = {0}; final long[] lastTap = {0};
        np.setOnClickListener(v -> {   // seven quick taps: developer mode (secrets list, Where was I? without the 12-hour wait)
            long t = System.currentTimeMillis();
            taps[0] = t - lastTap[0] < 600 ? taps[0] + 1 : 1; lastTap[0] = t;
            if (taps[0] == 7) { boolean on = !dev(); prefs().edit().putBoolean("dev", on).apply(); toast(on ? "Developer mode on: long-press NOW PLAYING for secrets" : "Developer mode off"); taps[0] = 0; }
        });
        np.setOnLongClickListener(v -> { if (!dev()) return false; secretsSheet(); return true; });
        bar.addView(np, new LinearLayout.LayoutParams(0, -2, 1));
        pSpeed = text(13, FG);   // speed, download and sound: small, together, out of the way of the words
        pSpeed.setTypeface(Typeface.DEFAULT_BOLD);
        pSpeed.setGravity(Gravity.CENTER);
        pSpeed.setPadding(dp(10), 0, dp(10), 0);
        pSpeed.setBackground(outline(LINE));
        pSpeed.setMinWidth(dp(48));
        pSpeed.setOnClickListener(v -> svc(s -> { float[] sp = {1f, 1.25f, 1.5f, 2f, 0.75f}; int k = 0; while (k < sp.length && sp[k] != s.speed) k++; s.setSpeed(sp[(k + 1) % sp.length]); }));
        LinearLayout.LayoutParams spd = new LinearLayout.LayoutParams(-2, dp(36));
        spd.rightMargin = dp(6);
        bar.addView(pSpeed, spd);
        pDl = text(17, FG);
        pDl.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams dll = new LinearLayout.LayoutParams(dp(40), dp(40));
        dll.rightMargin = dp(6);
        bar.addView(pDl, dll);
        TextView snd = text(18, FG);
        snd.setText("\u266a");
        snd.setGravity(Gravity.CENTER);
        snd.setBackground(outline(LINE));
        snd.setContentDescription("Sound: skip or turn down music, and even out episode volume");
        snd.setOnClickListener(v -> soundMenu());
        bar.addView(snd, new LinearLayout.LayoutParams(dp(40), dp(40)));
        c.addView(bar);

        pPage = new ScrollView(this);
        pPage.setVerticalScrollBarEnabled(false);
        pPage.setClipToPadding(false);
        LinearLayout body = column();
        pPage.addView(body);
        c.addView(pPage, new LinearLayout.LayoutParams(-1, 0, 1));
        LinearLayout c0 = c; c = body;   // the rest of the player is built into the scrolling page
        LinearLayout head = new LinearLayout(this);   // the art beside the title, so the words below get the room
        head.setGravity(Gravity.BOTTOM);
        bigArt = art(dp(16));
        bigArt.setElevation(dp(12));
        head.addView(bigArt, new LinearLayout.LayoutParams(dp(128), dp(128)));
        LinearLayout ht = column();
        ht.setPadding(dp(16), 0, 0, dp(2));
        pTitle = text(21, FG);
        pTitle.setTypeface(SERIF_B);
        pTitle.setMaxLines(3);
        pTitle.setEllipsize(TextUtils.TruncateAt.END);
        ht.addView(pTitle);
        pSub = text(13, DIM);
        pSub.setPadding(0, dp(4), 0, 0);
        ht.addView(pSub);
        head.addView(ht, new LinearLayout.LayoutParams(0, -2, 1));
        LinearLayout.LayoutParams hdl = new LinearLayout.LayoutParams(-1, -2);
        hdl.topMargin = dp(10);
        c.addView(head, hdl);

        seek = new SeekBar(this);
        seek.setMax(1000);
        seek.setPadding(dp(4), dp(16), dp(4), dp(6));
        seek.setProgressTintList(android.content.res.ColorStateList.valueOf(ACCENT));
        seek.setThumbTintList(android.content.res.ColorStateList.valueOf(FG));
        seek.setProgressBackgroundTintList(android.content.res.ColorStateList.valueOf(0x55FFFFFF));
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            public void onProgressChanged(SeekBar b, int v, boolean user) { PlayerService s = PlayerService.current; if (user && s != null) pAt.setText(Episode.clock((int) (v / 1000.0 * s.dur() / 1000))); }
            public void onStartTrackingTouch(SeekBar b) { dragging = true; }
            public void onStopTrackingTouch(SeekBar b) { dragging = false; PlayerService s = PlayerService.current; if (s != null) s.seekTo((int) (b.getProgress() / 1000.0 * s.dur())); }
        });
        LinearLayout.LayoutParams skl = new LinearLayout.LayoutParams(-1, -2);
        skl.setMargins(-dp(4), 0, -dp(4), 0);
        c.addView(seek, skl);
        LinearLayout times = new LinearLayout(this);
        pAt = text(13, DIM); pLen = text(13, DIM);
        times.addView(pAt, new LinearLayout.LayoutParams(0, -2, 1));
        times.addView(pLen);
        c.addView(times);

        LinearLayout ctl = new LinearLayout(this);
        ctl.setGravity(Gravity.CENTER_VERTICAL);
        ctl.setBaselineAligned(false);
        ctl.setPadding(0, dp(10), 0, dp(10));
        ctl.addView(fit(button("⏮", 26, v -> svc(s -> s.skip(-1))), 12, 26), new LinearLayout.LayoutParams(0, dp(64), 1));
        ctl.addView(fit(button("↺15", 17, v -> svc(s -> s.seekBy(-15))), 10, 17), new LinearLayout.LayoutParams(0, dp(64), 1));
        pPlay = text(30, ON_GOLD);
        pPlay.setGravity(Gravity.CENTER);
        pPlay.setBackground(round(ACCENT, dp(40)));
        pPlay.setElevation(dp(6));
        pPlay.setOnClickListener(v -> playPause());
        ctl.addView(pPlay, new LinearLayout.LayoutParams(dp(78), dp(78)));
        ctl.addView(fit(button("30↻", 17, v -> svc(s -> s.seekBy(30))), 10, 17), new LinearLayout.LayoutParams(0, dp(64), 1));
        ctl.addView(fit(button("⏭", 26, v -> svc(s -> s.skip(1))), 12, 26), new LinearLayout.LayoutParams(0, dp(64), 1));
        c.addView(ctl);
        pCtl = ctl;
        TextView along = text(15, ACCENT);   // play along: the wiki's live page (the line being read, who's just been named, the map)
        along.setTypeface(Typeface.DEFAULT_BOLD);
        along.setGravity(Gravity.CENTER);
        along.setText("◉  Play along  ·  the story as you hear it");
        GradientDrawable ab = round(0, dp(14));
        ab.setStroke(dp(2), ACCENT);
        along.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), ab, null));
        along.setPadding(dp(14), dp(12), dp(14), dp(12));
        along.setOnClickListener(v -> openWiki("live"));
        LinearLayout.LayoutParams alp = new LinearLayout.LayoutParams(-1, -2);
        alp.bottomMargin = dp(14);
        c.addView(along, alp);

        // READ ALONG: the paragraph being read, the sentence in it lit up; tap for the whole script
        readCard = column();
        readCard.setPadding(dp(18), dp(14), dp(18), dp(16));
        GradientDrawable rc = round(CARD, dp(20));
        rc.setStroke(dp(1), LINE);
        readCard.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), rc, null));
        readCard.setOnClickListener(v -> openScript());
        LinearLayout rh = new LinearLayout(this);
        rh.setGravity(Gravity.CENTER_VERTICAL);
        TextView rk = text(11, PILL_FG);
        rk.setText("READ ALONG");
        rk.setTypeface(MONO_B);
        rk.setLetterSpacing(0.14f);
        rh.addView(rk);
        View dot = new View(this);
        dot.setBackground(round(ACCENT, dp(3)));
        LinearLayout.LayoutParams dl2 = new LinearLayout.LayoutParams(dp(6), dp(6));
        dl2.setMargins(dp(8), 0, dp(8), 0);
        rh.addView(dot, dl2);
        readAt = text(12, DIM);
        rh.addView(readAt, new LinearLayout.LayoutParams(0, -2, 1));
        TextView rm = text(13, PILL_FG);   // the living map: follow the story on the map while it plays
        rm.setTypeface(Typeface.DEFAULT_BOLD);
        rm.setText("\u25ce Map");
        rm.setPadding(dp(8), dp(6), dp(14), dp(6));
        rm.setContentDescription("Follow this show on the map");
        rm.setOnClickListener(v -> openFollow());
        rh.addView(rm);
        TextView ro = text(13, PILL_FG);
        ro.setTypeface(Typeface.DEFAULT_BOLD);
        ro.setText("Open \u2197");
        rh.addView(ro);
        readCard.addView(rh);
        readText = text(18, FG);
        readText.setTypeface(SERIF_R);
        readText.setLineSpacing(0, 1.3f);
        // The whole script in one column under a fixed window, as lyrics apps do: the text never re-wraps, only the light
        // moves, and the phrase being said always starts on the window's second line, gliding up to it.
        readText.setPadding(0, 0, 0, readText.getLineHeight() * 5);   // room for the last lines to reach the reading line
        readScroll = new android.widget.ScrollView(this) {
            @Override public boolean onInterceptTouchEvent(android.view.MotionEvent ev) { return false; }
            @Override public boolean onTouchEvent(android.view.MotionEvent ev) { return false; }   // taps go to the card (opens the script)
        };
        readScroll.setVerticalScrollBarEnabled(false);
        readScroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        readScroll.setVerticalFadingEdgeEnabled(true);   // the window's edges fade: there is more above and below
        readScroll.setFadingEdgeLength(dp(26));
        readScroll.addView(readText, new android.widget.FrameLayout.LayoutParams(-1, -2));
        LinearLayout.LayoutParams rsl = new LinearLayout.LayoutParams(-1, readText.getLineHeight() * 7);
        rsl.topMargin = dp(10);
        readCard.addView(readScroll, rsl);
        readCard.setContentDescription("Read along with the script. Opens the whole script.");
        whereCard = buildWhere();
        LinearLayout.LayoutParams wcl = new LinearLayout.LayoutParams(-1, -2);
        wcl.topMargin = dp(12);
        c.addView(whereCard, wcl);
        LinearLayout.LayoutParams rcl = new LinearLayout.LayoutParams(-1, -2);
        rcl.topMargin = dp(12);
        c.addView(readCard, rcl);
        // who's here now: the characters, places and things named in the paragraph being read (and the one before)
        hereLabel = text(11, ACCENT);
        hereLabel.setText("WHO'S HERE NOW");
        hereLabel.setTypeface(MONO_B);
        hereLabel.setLetterSpacing(0.12f);
        hereLabel.setPadding(dp(4), dp(14), 0, dp(6));
        c.addView(hereLabel);
        hereRow = new Flow(this, dp(8));
        c.addView(hereRow);
        hereLabel.setVisibility(View.GONE);

        LinearLayout more = column();
        pNext = text(13, DIM);
        pNext.setOnClickListener(v -> svc(sv -> sv.skip(1)));
        LinearLayout nextRow = new LinearLayout(this);   // Up next, with the Autoplay switch beside it
        nextRow.setGravity(Gravity.CENTER_VERTICAL);
        nextRow.setPadding(0, dp(12), 0, 0);
        nextRow.addView(pNext, new LinearLayout.LayoutParams(0, -2, 1));
        pAuto = text(13, PILL_FG);
        pAuto.setTypeface(Typeface.DEFAULT_BOLD);
        pAuto.setPadding(dp(12), dp(6), dp(12), dp(6));
        pAuto.setOnClickListener(v -> { prefs().edit().putBoolean("auto_next", !prefs().getBoolean("auto_next", true)).apply(); markAuto(); });
        markAuto();
        nextRow.addView(pAuto);
        more.addView(nextRow);
        pDesc = text(14, DIM);
        pDesc.setLineSpacing(0, 1.25f);
        pDesc.setPadding(0, dp(10), 0, dp(8));
        pPremise = text(17, FG);   // this show's own setup, no spoilers (research/premises_*.json)
        pPremise.setTypeface(SERIF_R);
        pPremise.setLineSpacing(0, 1.3f);
        pPremise.setPadding(0, 0, 0, dp(4));
        pPremiseK = kicker("THIS EPISODE");
        more.addView(pPremiseK);
        more.addView(pPremise);
        more.addView(pDesc);
        pGuide = column();   // the story it belongs to, and the people, places and maps in it (filled per episode)
        more.addView(pGuide);
        pMusicK = kicker("MUSIC");   // the same section label as the rest of the player
        more.addView(pMusicK);
        pMusic = text(15, DIM);
        pMusic.setLineSpacing(0, 1.35f);
        pMusic.setPadding(dp(2), 0, 0, dp(6));
        pMusic.setMovementMethod(android.text.method.LinkMovementMethod.getInstance());
        pMusic.setHighlightColor(0x00000000);
        more.addView(pMusic);
        pWiki = text(14, ACCENT);
        pWiki.setTypeface(Typeface.DEFAULT_BOLD);
        pWiki.setPadding(0, dp(10), 0, dp(24));
        pWiki.setText("\u2630  About this episode in the wiki  \u203a");
        pWiki.setOnClickListener(v -> { Episode e = shownEp(); if (e != null) openWiki(e.id.replace(":", "-")); });
        more.addView(pWiki);
        c.addView(more);
        final View tail = new View(this);   // room to scroll until the controls pin, however short the page below them
        c.addView(tail, new LinearLayout.LayoutParams(-1, 0));
        final LinearLayout bodyF = body;
        bodyF.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, orr, ob) -> {
            int need = Math.max(0, pPage.getHeight() - (bodyF.getHeight() - tail.getHeight() - pCtl.getBottom()) + dp(8));
            if (tail.getLayoutParams().height != need) { tail.getLayoutParams().height = need; ui.post(tail::requestLayout); }
        });
        c = c0;

        // the compact bar: once the big controls scroll away, the episode and its controls stay pinned under the top bar
        pStick = new LinearLayout(this);
        pStick.setGravity(Gravity.CENTER_VERTICAL);
        pStick.setPadding(dp(14), dp(8), dp(10), dp(8));
        pStick.setBackground(round(0xF21F1A17, dp(16)));
        pStick.setElevation(dp(8));
        pStickArt = art(dp(8));
        pStick.addView(pStickArt, new LinearLayout.LayoutParams(dp(42), dp(42)));
        LinearLayout st = column();
        st.setPadding(dp(12), 0, dp(6), 0);
        pStickTitle = text(15, FG); pStickTitle.setTypeface(Typeface.DEFAULT_BOLD); oneLine(pStickTitle);
        pStickTime = text(12, DIM); oneLine(pStickTime);
        st.addView(pStickTitle); st.addView(pStickTime);
        pStick.addView(st, new LinearLayout.LayoutParams(0, -2, 1));
        pStick.addView(fit(button("↺15", 14, v -> svc(s -> s.seekBy(-15))), 10, 14), new LinearLayout.LayoutParams(dp(46), dp(46)));
        pStickPlay = text(18, ON_GOLD);
        pStickPlay.setGravity(Gravity.CENTER);
        pStickPlay.setBackground(round(ACCENT, dp(23)));
        pStickPlay.setOnClickListener(v -> playPause());
        LinearLayout.LayoutParams spl = new LinearLayout.LayoutParams(dp(46), dp(46));
        spl.setMargins(dp(2), 0, dp(2), 0);
        pStick.addView(pStickPlay, spl);
        pStick.addView(fit(button("30↻", 14, v -> svc(s -> s.seekBy(30))), 10, 14), new LinearLayout.LayoutParams(dp(46), dp(46)));
        pStick.setOnClickListener(v -> pPage.smoothScrollTo(0, 0));   // tap the bar: back to the full player
        FrameLayout strip = new FrameLayout(this);   // the pinned bar sits on a solid strip, so the page never shows around it
        strip.setPadding(dp(12), dp(2), dp(12), dp(10));
        strip.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{BG, BG, 0x0014110F}));
        strip.addView(pStick, new FrameLayout.LayoutParams(-1, -2));
        pStick.setBackground(round(0xFF272120, dp(16)));
        FrameLayout.LayoutParams skl2 = new FrameLayout.LayoutParams(-1, -2, Gravity.TOP);
        skl2.topMargin = dp(56);
        player.addView(strip, skl2);
        strip.setVisibility(View.INVISIBLE);
        pStick.setVisibility(View.VISIBLE);
        final View pStickBox = strip;
        pPage.setOnScrollChangeListener((v, x, y, ox, oy) -> {
            boolean show = y > pCtl.getTop() - dp(24);
            if (show != (pStickBox.getVisibility() == View.VISIBLE)) {
                if (show) { pStickBox.setAlpha(0f); pStickBox.setTranslationY(-dp(8)); pStickBox.setVisibility(View.VISIBLE); pStickBox.animate().alpha(1f).translationY(0).setDuration(160).start(); }
                else pStickBox.animate().alpha(0f).setDuration(120).withEndAction(() -> pStickBox.setVisibility(View.INVISIBLE)).start();
            }
        });
        player.setVisibility(View.GONE);
        player.setElevation(dp(12));   // above the sticky tabs (elevation 4), whatever the order
        root.addView(player, new FrameLayout.LayoutParams(-1, -1));
    }

    /** The paragraph being read, with the sentence most likely being spoken lit up. Paragraphs carry a start time
     *  only, so the sentence is placed by how far through the paragraph's time we are (by length of text). */
    void readAlong(Episode e, int posMs) {
        if (readCard.getVisibility() != View.VISIBLE || !e.id.equals(scriptFor) || sText.isEmpty()) return;
        posMs += lagMs;   // measured per show (assets/scripts/offsets.json): where the transcript's clock sits against the voice
        int i = paraAt(posMs);
        String t = sText.get(i);
        boolean gap = inGap(i, posMs), before = posMs < pStart(i);   // nothing lit in the music between paragraphs
        List<int[]> sent = new ArrayList<>();   // [start, end) of each phrase: a sentence, or a clause of a long one
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("[^.!?\u2026,;:\u2014]+(?:[.!?\u2026,;:\u2014]+[\"'\u201d\u2019)]*)?\\s*").matcher(t);
        while (m.find()) if (m.end() > m.start()) sent.add(new int[]{m.start(), m.end()});
        for (int q = 0; q + 1 < sent.size(); ) {   // a clause of a few words joins the next, so the light moves in phrases, not flickers
            if (t.substring(sent.get(q)[0], sent.get(q)[1]).trim().split("\\s+").length < 6) { sent.get(q)[1] = sent.get(q + 1)[1]; sent.remove(q + 1); }
            else q++;
        }
        if (sent.isEmpty()) sent.add(new int[]{0, t.length()});
        int k = 0;
        int at = charAt(i, posMs);
        while (k + 1 < sent.size() && sent.get(k)[1] <= at) k++;
        String key = e.id + "#" + i + "#" + (gap ? (before ? "b" : "a") : k);
        if (key.equals(readKey)) return;
        readKey = key;
        if (!numbersShowing) readAt.setText("following " + Episode.clock(sAt.get(i)));
        maybeNumbers();
        if (!(e.id + "#" + sText.size()).equals(raDocFor)) buildReadDoc(e);
        boolean song = t.startsWith("\u266a");
        int p0 = raParaStart[i], a0 = p0 + (song ? 0 : sent.get(k)[0]), a1 = p0 + (song ? t.length() : Math.min(t.length(), sent.get(k)[1]));
        if (gap) a0 = a1 = p0 + (before ? 0 : t.length());
        android.text.Spannable doc = (android.text.Spannable) readText.getText();
        span(doc, raPast, 0, a0);   // colour spans only: moving them never re-wraps the text
        span(doc, raNow, a0, a1);
        span(doc, raBg, a0, song ? a0 : a1);
        span(doc, raNext, a1, doc.length());
        final int g0 = a0; readText.post(() -> glideTo(g0));
    }

    /** Set a colour span, or drop it where it would be empty (a zero-length exclusive span throws). */
    static void span(android.text.Spannable doc, Object o, int a, int b) {
        if (b > a) doc.setSpan(o, a, b, android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE); else doc.removeSpan(o);
    }

    /** One column of every paragraph (lyrics in italics), set once per show. */
    void buildReadDoc(Episode e) {
        android.text.SpannableStringBuilder b = new android.text.SpannableStringBuilder();
        raParaStart = new int[sText.size()];
        for (int n = 0; n < sText.size(); n++) {
            if (n > 0) b.append("\n");
            raParaStart[n] = b.length();
            b.append(sText.get(n));
            if (sText.get(n).startsWith("\u266a")) b.setSpan(new android.text.style.StyleSpan(Typeface.ITALIC), raParaStart[n], b.length(), 0);
        }
        readText.setText(b, TextView.BufferType.SPANNABLE);
        readScroll.scrollTo(0, 0);
        raDocFor = e.id + "#" + sText.size();
    }

    /** Bring the phrase starting at offset a0 to the window's second line: a short glide forward, a jump for a seek. */
    void glideTo(int a0) {
        android.text.Layout L = readText.getLayout();
        if (L == null || a0 > readText.getText().length()) return;
        int lh = readText.getLineHeight(), line = L.getLineForOffset(a0);
        int target = Math.max(0, L.getLineTop(line) - lh), cur = readScroll.getScrollY();
        if (readGlide != null) readGlide.cancel();
        if (target == cur) return;
        if (target < cur || target - cur > lh * 16) { readScroll.scrollTo(0, target); return; }   // back, or far ahead: a seek
        readGlide = android.animation.ObjectAnimator.ofInt(readScroll, "scrollY", cur, target).setDuration(Math.min(900, 380 + 70 * (target - cur) / lh));
        readGlide.setInterpolator(new android.view.animation.DecelerateInterpolator(1.6f));
        readGlide.start();
    }

    /** Below the description: the story this show belongs to (premise, which part), then the wiki's people, places,
     *  things and maps for it. Names in a show you haven't finished wait behind one tap, so nothing is given away. */
    void fillGuide(Episode e) {
        pGuide.removeAllViews();
        if (guide == null) try { guide = new org.json.JSONObject(new String(Episode.read(getAssets().open("player.json")), "UTF-8")); } catch (Exception x) { guide = new org.json.JSONObject(); }
        org.json.JSONObject g = guide.optJSONObject(e.id);
        String prem = g == null ? "" : g.optString("premise");
        pPremise.setText(prem);
        pPremise.setVisibility(prem.isEmpty() ? View.GONE : View.VISIBLE);
        pPremiseK.setVisibility(pPremise.getVisibility());
        if (g == null) return;
        org.json.JSONArray st = g.optJSONArray("stories");
        if (st != null && st.length() > 0) {
            pGuide.addView(kicker(st.length() == 1 ? "THE STORY" : "THE STORIES"));
            for (int i = 0; i < st.length(); i++) {
                org.json.JSONObject o = st.optJSONObject(i);
                LinearLayout card = column();
                card.setPadding(dp(14), dp(12), dp(14), dp(12));
                card.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), round(0x14FFFFFF, dp(14)), null));
                LinearLayout top = new LinearLayout(this);
                top.setGravity(Gravity.CENTER_VERTICAL);
                TextView n = text(16, FG);
                n.setTypeface(SERIF_B);
                n.setText(o.optString("name"));
                top.addView(n, new LinearLayout.LayoutParams(0, -2, 1));
                if (o.optInt("of") > 0) {
                    TextView part = text(12, PILL_FG);
                    part.setTypeface(Typeface.DEFAULT_BOLD);
                    part.setText("Part " + o.optInt("part") + " of " + o.optInt("of"));
                    part.setPadding(dp(10), dp(4), dp(10), dp(4));
                    part.setBackground(round(PILL, dp(12)));
                    top.addView(part);
                }
                card.addView(top);
                if (!o.optString("premise").isEmpty()) {
                    TextView pr = text(14, DIM);
                    pr.setLineSpacing(0, 1.2f);
                    pr.setPadding(0, dp(6), 0, 0);
                    pr.setText(o.optString("premise"));
                    card.addView(pr);
                }
                TextView more = text(13, ACCENT);
                more.setTypeface(Typeface.DEFAULT_BOLD);
                more.setPadding(0, dp(8), 0, 0);
                more.setText("Read about the story  \u203a");
                card.addView(more);
                final String id = o.optString("id");
                card.setOnClickListener(v -> openWiki(id));
                LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-1, -2);
                cl.bottomMargin = dp(8);
                pGuide.addView(card, cl);
            }
        }
        org.json.JSONArray people = g.optJSONArray("people"), places = g.optJSONArray("places"), things = g.optJSONArray("things");
        int count = (people == null ? 0 : people.length()) + (places == null ? 0 : places.length()) + (things == null ? 0 : things.length());
        if (count == 0) return;
        LinearLayout box = column();
        org.json.JSONArray maps = new org.json.JSONArray();
        org.json.JSONArray unmapped = new org.json.JSONArray();   // a place that's on a map is listed once, under On the map
        if (places != null) for (int i = 0; i < places.length(); i++) { org.json.JSONArray x = places.optJSONArray(i); if (x == null) continue; if (x.length() > 2) maps.put(x); else unmapped.put(x); }
        entityRow(box, "PEOPLE", people, false);
        entityRow(box, "PLACES", unmapped, false);
        entityRow(box, "THINGS", things, false);
        entityRow(box, "ON THE MAP", maps, true);
        pGuide.addView(kicker("IN THIS EPISODE"));
        if (heard(e)) { pGuide.addView(box); return; }
        LinearLayout reveal = new LinearLayout(this);   // not heard yet: the names could give things away, so they wait for a tap
        reveal.setGravity(Gravity.CENTER_VERTICAL);
        reveal.setPadding(dp(16), dp(12), dp(12), dp(12));
        reveal.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), round(0x14FFFFFF, dp(16)), null));
        LinearLayout rt = column();
        TextView r1 = text(15, FG);
        r1.setTypeface(Typeface.DEFAULT_BOLD);
        r1.setText(count + (count == 1 ? " page" : " pages") + " in the wiki");
        TextView r2 = text(13, DIM);
        r2.setText("People, places and things. Hidden until you've heard it, in case they give something away.");
        r2.setPadding(0, dp(2), dp(8), 0);
        rt.addView(r1); rt.addView(r2);
        reveal.addView(rt, new LinearLayout.LayoutParams(0, -2, 1));
        TextView pill = text(14, ON_GOLD);
        pill.setTypeface(Typeface.DEFAULT_BOLD);
        pill.setText("Show");
        pill.setGravity(Gravity.CENTER);
        pill.setPadding(dp(16), 0, dp(16), 0);
        pill.setBackground(round(ACCENT, dp(18)));
        reveal.addView(pill, new LinearLayout.LayoutParams(-2, dp(36)));
        reveal.setContentDescription(count + " wiki pages for this episode, hidden in case of spoilers. Tap to show.");
        reveal.setOnClickListener(v -> { int at = pGuide.indexOfChild(v); pGuide.removeView(v); pGuide.addView(box, at); });
        pGuide.addView(reveal);
    }

    TextView kicker(String s) {
        TextView k = text(11, ACCENT);
        k.setText(s);
        k.setTypeface(MONO_B);
        k.setLetterSpacing(0.12f);
        k.setPadding(dp(2), dp(18), 0, dp(8));
        return k;
    }

    /** One labelled, side-scrolling row of wiki chips; a tap opens that page (or the map, centred on the place). */
    void entityRow(LinearLayout box, String label, org.json.JSONArray items, boolean map) {
        if (items == null || items.length() == 0) return;
        TextView l = text(11, DIM);
        l.setText(label);
        l.setLetterSpacing(0.1f);
        l.setPadding(dp(2), dp(6), 0, dp(4));
        box.addView(l);
        Flow row = new Flow(this, dp(8));   // wraps onto more lines, so no chip is cut off at the screen's edge
        for (int i = 0; i < items.length(); i++) {
            org.json.JSONArray x = items.optJSONArray(i);
            if (x == null) continue;
            final String target = map ? x.optString(2) : x.optString(0);
            TextView ch = text(14, FG);
            ch.setText((map ? "\u25cb  " : "") + x.optString(1));
            ch.setPadding(dp(14), dp(8), dp(14), dp(8));
            ch.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), round(map ? PILL : 0x1AFFFFFF, dp(18)), null));
            if (map) ch.setTextColor(PILL_FG);
            ch.setOnClickListener(v -> openWiki(target));
            row.addView(ch);
        }
        box.addView(row);
    }

    // ---- the wiki, bundled in assets/wiki (works offline) ----
    void buildWiki() {
        wiki = new FrameLayout(this);
        wiki.setBackgroundColor(BG);
        wiki.setClickable(true); wiki.setFocusable(false);
        wiki.setElevation(dp(6));   // over the show's page and its pinned tabs; under the mini player (8), the bar (10) and the player (12)
        wikiView = new android.webkit.WebView(this);
        android.webkit.WebSettings ws = wikiView.getSettings();
        ws.setJavaScriptEnabled(true);        // the wiki is our own page, built from our own data
        ws.setDomStorageEnabled(true);        // remembers "show spoilers"
        ws.setAllowContentAccess(false);      // the wiki needs no content:// or file:// (its own file:///android_asset still loads)
        ws.setAllowFileAccess(false);
        wikiView.setBackgroundColor(BG);
        wikiView.addJavascriptInterface(new Object() {   // the wiki says which section it's showing, so the bar can light it
            @android.webkit.JavascriptInterface public void tab(String t, String hash) { ui.post(() -> wikiSaid(t, hash)); }
            @android.webkit.JavascriptInterface public void unfollow() { ui.post(() -> following = false); }
            @android.webkit.JavascriptInterface public void ctl(String c, int t) { ui.post(() -> liveCtl(c, t)); }   // the live page's play/pause, skips and seeks
            @android.webkit.JavascriptInterface public void found(String id) { if (id.matches("[a-z]+")) prefs().edit().putBoolean("secret_" + id, true).apply(); }
        }, "AMVApp");
        wikiView.setWebViewClient(new android.webkit.WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(android.webkit.WebView v, android.webkit.WebResourceRequest r) {
                String u = r.getUrl().toString();
                if (u.startsWith("file:///android_asset/")) return false;
                if (u.startsWith("amv://play")) { playFromWiki(r.getUrl()); return true; }
                if (u.startsWith("amv://script")) { Episode e = ep(r.getUrl().getQueryParameter("ep")); if (e != null) readScript(e); return true; }
                if (u.startsWith("amv://close")) { showSection(LISTEN); return true; }
                try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (Exception ignored) {}   // Sean's sites etc. open in the browser
                return true;
            }
            @Override public void onPageFinished(android.webkit.WebView v, String url) {
                if (pendingJs != null) { v.evaluateJavascript(pendingJs, null); pendingJs = null; }
            }
        });
        wiki.addView(wikiView, new FrameLayout.LayoutParams(-1, -1));
        wiki.setVisibility(View.GONE);
        root.addView(wiki, new FrameLayout.LayoutParams(-1, -1));
    }

    // ---- the bottom bar ----
    void buildBar() {
        int[] icons = {R.drawable.nav_listen, R.drawable.nav_wiki, R.drawable.nav_search, R.drawable.nav_wander, R.drawable.nav_map};
        bar = new LinearLayout(this);
        bar.setBackground(Theme.tornBar(this, BAR_BG));   // aged paper with a torn top edge (the redesign)
        bar.setElevation(dp(10)); bar.setOutlineProvider(null);   // above the pages (the wiki has its own elevation), with no square shadow over the torn edge
        bar.setPadding(dp(4), dp(16), dp(4), dp(4));
        bar.setBaselineAligned(false);
        bar.setClickable(true); bar.setFocusable(false);   // taps between the buttons don't fall through to the page; the remote focuses the buttons, not the bar
        for (int i = 0; i < BAR.length; i++) {
            final int k = i;
            LinearLayout it = column();
            it.setGravity(Gravity.CENTER_HORIZONTAL);
            ImageView ic = new ImageView(this);
            ic.setImageResource(icons[i]);
            ic.setScaleType(ImageView.ScaleType.CENTER);
            it.addView(ic, new LinearLayout.LayoutParams(dp(56), dp(30)));
            TextView l = text(12, DIM);
            l.setText(BAR[i]);
            l.setGravity(Gravity.CENTER);
            l.setPadding(0, dp(3), 0, 0);
            l.setSingleLine(true);
            it.addView(l, new LinearLayout.LayoutParams(-1, -2));
            it.setContentDescription(BAR[i]);
            it.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x1AFFFFFF), null, null));
            it.setOnClickListener(v -> setSection(k));
            bar.addView(it, new LinearLayout.LayoutParams(0, -1, 1));
            barItems.add(it);
        }
        root.addView(bar, new FrameLayout.LayoutParams(-1, dp(76), Gravity.BOTTOM));   // its top 10 dp is the torn edge, over the page
        getWindow().setNavigationBarColor(BAR_BG);   // the bar runs on into the system's
        // the keyboard (searching the wiki, Fill the gaps) gets the screen; the bar and mini player step aside
        root.getViewTreeObserver().addOnGlobalLayoutListener(() -> {
            android.graphics.Rect r = new android.graphics.Rect();
            root.getWindowVisibleDisplayFrame(r);
            int h = root.getRootView().getHeight();
            boolean up = h - r.bottom > h * 0.15;
            if (up != imeUp) { imeUp = up; layoutBottom(); }
        });
        root.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> { if (r - l != or - ol || b - t != ob - ot) ui.post(() -> { applyLayout(); turned(r - l > b - t); }); });   // turning, resizing
        markBar();
        layoutBottom();
    }

    /** Light the current section: a soft pill behind its icon, as Material's navigation bar does. */
    void markBar() {
        for (int i = 0; i < barItems.size(); i++) {
            boolean on = i == section;
            LinearLayout it = barItems.get(i);
            ImageView ic = (ImageView) it.getChildAt(0);
            TextView l = (TextView) it.getChildAt(1);
            boolean was = it.isSelected();
            ic.setImageTintList(android.content.res.ColorStateList.valueOf(on ? ACCENT : DIM));   // the active tab in gold, the rest all the same dim
            l.setTextColor(on ? ACCENT : DIM);
            l.setTypeface(on ? Typeface.DEFAULT_BOLD : Typeface.DEFAULT);
            it.setSelected(on);
            if (on && !was) { ic.setScaleX(0.55f); ic.animate().scaleX(1f).setDuration(180).setInterpolator(new android.view.animation.DecelerateInterpolator()).start(); }
        }
    }

    /** Where the bar, the mini player and the pages' bottoms go (the mini player floats just above the bar). */
    void layoutBottom() {
        if (bar == null) return;
        bar.setVisibility(imeUp ? View.GONE : View.VISIBLE);
        View m = miniCard();
        boolean mini = miniShown && !imeUp && !(wiki.getVisibility() == View.VISIBLE && "live".equals(wikiHash));
        m.setVisibility(mini ? View.VISIBLE : View.GONE);
        int barH = imeUp || rail ? 0 : dp(66);   // a side rail (wide screens) takes no height
        FrameLayout.LayoutParams ml = (FrameLayout.LayoutParams) m.getLayoutParams();
        if (ml.bottomMargin != barH + dp(8)) { ml.bottomMargin = barH + dp(8); m.setLayoutParams(ml); }
        int miniH = mini ? (m.getHeight() > 0 ? m.getHeight() : dp(71)) + dp(8) : 0;
        list.setPadding(0, 0, 0, barH + miniH + dp(8));
        FrameLayout.LayoutParams wl = (FrameLayout.LayoutParams) wikiView.getLayoutParams();   // the wiki ends above them, so nothing of it hides behind
        if (wl.bottomMargin != barH + miniH) { wl.bottomMargin = barH + miniH; wikiView.setLayoutParams(wl); }
        applyLayout();
    }

    // ---- wide screens (tablets, phones in landscape): a centred column; over 840 dp a side rail, and the list and player side by side ----
    boolean rail; int layoutKey;
    /** Play along by turning the phone: sideways while the player is open and playing opens the live page; upright again goes back. */
    void turned(boolean landscape) {
        if (TV || landscape == wasLandscape) { wasLandscape = landscape; return; }
        wasLandscape = landscape;
        PlayerService s = PlayerService.current;
        if (landscape && player.getVisibility() == View.VISIBLE && s != null && s.playing()) { autoLive = true; openWiki("live"); }
        else if (!landscape && autoLive && "live".equals(wikiHash) && wiki.getVisibility() == View.VISIBLE) { autoLive = false; onBackPressed(); }
    }

    void applyLayout() {
        int w = root.getWidth();
        if (w == 0 || bar == null) return;
        float dpW = w / getResources().getDisplayMetrics().density;
        boolean wide = dpW >= 840, open = player.getVisibility() == View.VISIBLE || script.getVisibility() == View.VISIBLE;
        int key = (w * 4 + (wide ? 2 : 0) + (open ? 1 : 0)) * 31 + root.getHeight();
        if (key == layoutKey) return;
        layoutKey = key;
        if (wide != rail) { rail = wide; buildRail(); layoutKey = 0; layoutBottom(); return; }
        int railW = rail ? dp(92) : 0, content = w - railW;
        if (rail) { int each = Math.min(dp(76), (root.getHeight() - dp(28)) / Math.max(1, barItems.size()));   // short screens: the five tabs share the height
            for (LinearLayout it : barItems) { LinearLayout.LayoutParams lp = (LinearLayout.LayoutParams) it.getLayoutParams(); if (lp.height != each) { lp.height = each; it.setLayoutParams(lp); } } }
        boolean split = rail && open;   // the list stays beside the player
        int listW = split ? content - Math.min(content / 2, dp(560)) : content, playW = content - (split ? listW : 0);
        int col = Math.min(listW, dp(rail ? 720 : 680)), side = Math.max(0, (listW - col) / 2);
        margins(list, railW, content - listW); margins(stickyTabs, railW, content - listW);
        list.setPadding(side, list.getPaddingTop(), side, list.getPaddingBottom());
        View top = (View) headArt.getParent();   // the cover header follows the window, as it turns
        ViewGroup.LayoutParams tl = top.getLayoutParams();
        int th = Math.min(col, Math.max(dp(260), (int) (root.getHeight() * 0.42)));
        if (tl.height != th) { tl.height = th; top.setLayoutParams(tl); }
        stickyTabs.setPadding(side, stickyTabs.getPaddingTop(), side, stickyTabs.getPaddingBottom());
        margins(wiki, railW, 0);
        for (FrameLayout f : new FrameLayout[]{player, script}) {
            margins(f, railW + (split ? listW : 0), 0);
            View c = f.getChildAt(f.getChildCount() - 1);   // the player's (or script's) column, held to a readable width
            FrameLayout.LayoutParams cl = (FrameLayout.LayoutParams) c.getLayoutParams();
            cl.width = playW > dp(720) ? dp(720) : -1; cl.gravity = Gravity.CENTER_HORIZONTAL; c.setLayoutParams(cl);
        }
        View m = miniCard();
        FrameLayout.LayoutParams ml = (FrameLayout.LayoutParams) m.getLayoutParams();
        ml.leftMargin = railW + side + dp(10); ml.rightMargin = content - listW + side + dp(10); m.setLayoutParams(ml);
    }
    void margins(View v, int left, int right) {
        FrameLayout.LayoutParams l = (FrameLayout.LayoutParams) v.getLayoutParams();
        if (l.leftMargin == left && l.rightMargin == right) return;
        l.leftMargin = left; l.rightMargin = right; v.setLayoutParams(l);
    }
    /** The bar as a bottom strip (phones) or a side rail (wide screens). */
    void buildRail() {
        bar.setOrientation(rail ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
        bar.setBackground(Theme.tornBar(this, BAR_BG));
        bar.setPadding(rail ? dp(4) : dp(4), rail ? dp(24) : dp(16), rail ? dp(14) : dp(4), dp(4));
        bar.setGravity(rail ? Gravity.CENTER_HORIZONTAL : Gravity.NO_GRAVITY);
        for (LinearLayout it : barItems) it.setLayoutParams(rail ? new LinearLayout.LayoutParams(-1, dp(76)) : new LinearLayout.LayoutParams(0, -1, 1));
        root.updateViewLayout(bar, rail ? new FrameLayout.LayoutParams(dp(92), -1, Gravity.START) : new FrameLayout.LayoutParams(-1, dp(76), Gravity.BOTTOM));
        for (LinearLayout it : barItems) it.setGravity(rail ? Gravity.CENTER : Gravity.CENTER_HORIZONTAL);
    }

    /** A tap on the bar. Tapping the section you're in takes it back to its start. */
    void setSection(int s) {
        boolean again = s == section, fromListen = section == LISTEN;
        playerReturn = 0;
        if (s == LISTEN) {
            if (again) list.smoothScrollToPositionFromTop(0, 0, 300);
            showSection(LISTEN);
            return;
        }
        String want = BAR_TAB[s];
        boolean there = want.equals(wikiTab) && wikiView.getUrl() != null;   // the wiki is already showing this section (left it here earlier)
        showSection(s);
        int idx;
        if (s == SEARCH) idx = there && !again ? curIndex() : wikiGo(null, "appSearch()");   // the search panel; its own history entry closes it on Back
        else if (again) idx = wikiGo(s == WIKI ? "" : want, s == WANDER ? "route()" : null);   // home, a fresh wander, the whole atlas
        else if (there) idx = curIndex();
        else idx = wikiGo(lastHash.containsKey(want) ? lastHash.get(want) : s == WIKI ? "" : want, null);
        if (fromListen) wikiBase = idx;
    }

    /** Show a section without moving the wiki. */
    void showSection(int s) {
        if (s != MAP) following = false;   // the living map stops when you leave the map
        boolean wasHidden = wiki.getVisibility() != View.VISIBLE;
        section = s;
        if (s == LISTEN) wiki.setVisibility(View.GONE);
        else {
            wiki.setVisibility(View.VISIBLE);
            if (wasHidden) { wiki.setAlpha(0f); wiki.animate().alpha(1f).setDuration(140).start(); }
        }
        markBar();
    }

    /** The wiki reports where it is (tellApp() in index.html): the bar follows links between sections. */
    /** The live page's buttons: toggle, back (15 s), fwd (30 s), seek (to t seconds). Nothing playing: the last show starts. */
    void liveCtl(String c, int t) {
        PlayerService s = PlayerService.current;
        if (s == null || s.now() == null || "toggle".equals(c)) playPause();
        else if ("back".equals(c)) s.seekBy(-15);
        else if ("fwd".equals(c)) s.seekBy(30);
        else if ("seek".equals(c) && t >= 0) s.seekTo(t * 1000);
        posSent = 0;   // tell the page where it really is on the next tick
    }

    void wikiSaid(String t, String hash) {
        boolean wasLive = "live".equals(wikiHash);
        wikiTab = t; wikiHash = hash;
        if (wasLive != "live".equals(hash)) { if (!"live".equals(hash)) autoLive = false; layoutBottom(); }   // the live page has its own controls: no mini player over it
        if (!"search".equals(t)) lastHash.put(t, hash);
        if (section == LISTEN) return;
        for (int i = 1; i < BAR_TAB.length; i++) if (BAR_TAB[i].equals(t) && section != i) { section = i; markBar(); }
    }

    /** The show you're on (the last one played), for the wiki's "Recent" order: "amv:24" -> "24". */
    String atParam() { String l = prefs().getString("last", ""); return l.startsWith("amv:") ? l.substring(4) : ""; }
    /** Seconds into that show, so the wiki meets its people and places as the story reaches them; live while it plays. */
    int posParam() {
        PlayerService s = PlayerService.current; String last = prefs().getString("last", "");
        return (s != null && s.now() != null && s.now().id.equals(last) ? s.pos() : prefs().getInt("pos_" + last, 0)) / 1000;
    }

    /** Every other show you've started and not finished, "30:1200,41:95" (show:seconds), so the wiki keeps what each
     *  revealed when you jump to another show (only the last one played used to count). */
    String partParam() {
        StringBuilder b = new StringBuilder(); String last = prefs().getString("last", "");
        for (Episode e : all) { int ms = prefs().getInt("pos_" + e.id, 0);
            if (e.id.startsWith("amv:") && !e.id.equals(last) && !heard(e) && ms > 0) b.append(b.length() == 0 ? "" : ",").append(e.id.substring(4)).append(':').append(ms / 1000); }
        return b.toString();
    }

    int curIndex() { android.webkit.WebBackForwardList h = wikiView.copyBackForwardList(); return h.getSize() == 0 ? 0 : h.getCurrentIndex(); }

    /** Move the wiki to a page (null: stay) and run some script there; returns the history index it will be at. */
    int wikiGo(String hash, String js) {
        StringBuilder heard = new StringBuilder();   // episodes you've finished: their spoilers show openly in the wiki ("amv:24" -> "24")
        for (Episode e : all) if (heard(e) && e.id.startsWith("amv:")) heard.append(heard.length() == 0 ? "" : ",").append(e.id.substring(4));
        if (wikiView.getUrl() == null) {
            wikiView.loadUrl("file:///android_asset/wiki/index.html?heard=" + heard + "&at=" + atParam() + "&pos=" + posParam() + "&part=" + partParam() + (TV ? "&tv=1" : "") + (hash == null || hash.isEmpty() ? "" : "#" + hash));
            pendingJs = "setSecrets(" + org.json.JSONObject.quote(secretsStr()) + ");route();" + (js == null ? "" : js);
            return 0;
        }
        boolean moves = hash != null && !hash.equals(wikiHash);
        wikiView.evaluateJavascript("setSecrets(" + org.json.JSONObject.quote(secretsStr()) + ");setHeard(" + org.json.JSONObject.quote(heard.toString()) + ".split(',').filter(Boolean)," + org.json.JSONObject.quote(atParam()) + "," + posParam() + "," + org.json.JSONObject.quote(partParam()) + ");"
                + (moves ? "location.hash = " + org.json.JSONObject.quote(hash) + ";" : "") + (js == null ? "" : js), null);
        return curIndex() + (moves ? 1 : 0);
    }

    /** Open the wiki at a page ("" = main page, "amv-14" = that episode). */
    /** A name in the script that has a wiki page: tinted, and tapping it opens the page. */
    static class WikiLink extends android.text.style.CharacterStyle {
        final String id;
        WikiLink(String id) { this.id = id; }
        @Override public void updateDrawState(android.text.TextPaint tp) { tp.setColor(0xFFF0B860); tp.setUnderlineText(false); tp.bgColor = 0x1FE8A33D; }
    }

    java.util.regex.Pattern linkRe;
    java.util.Map<String, String> linkIds = new java.util.HashMap<>(), linkNames = new java.util.HashMap<>();
    java.util.Map<String, org.json.JSONObject> linkAlt = new java.util.HashMap<>();   // a name two people share: {"amv:26": page id}

    /** The page a name means in this show: "Albert" in AMV 26 is Budgie's brother, elsewhere Edna's husband. */
    String linkId(String name, String epId) {
        org.json.JSONObject alt = linkAlt.get(name);
        String id = alt != null && epId != null ? alt.optString(epId, null) : null;
        return id != null ? id : linkIds.get(name);
    }

    /** Names from assets/wikilinks.json, longest first, as one pattern. */
    java.util.regex.Pattern linkPattern() {
        if (linkRe != null) return linkRe;
        StringBuilder b = new StringBuilder();
        try {
            org.json.JSONArray a = new org.json.JSONArray(new String(Episode.read(getAssets().open("wikilinks.json")), "UTF-8"));
            for (int i = 0; i < a.length(); i++) {
                String n = a.getJSONArray(i).getString(0);
                if (n.startsWith("Sherwin") || n.equals("Sleeves")) continue;   // the narrator is in every paragraph
                linkIds.put(n, a.getJSONArray(i).getString(1));
                linkNames.put(a.getJSONArray(i).getString(1), a.getJSONArray(i).optString(2, n));   // the page's own title
                org.json.JSONObject alt = a.getJSONArray(i).optJSONObject(3);
                if (alt != null) { linkAlt.put(n, alt); }
                b.append(b.length() == 0 ? "" : "|").append(java.util.regex.Pattern.quote(n));
            }
        } catch (Exception ignored) {}
        linkRe = java.util.regex.Pattern.compile("(?<![\\w'])(" + (b.length() == 0 ? "\\Z\\A" : b) + ")(?![\\w])");
        return linkRe;
    }

    /** A story outside AMV (Sean's own serials) links names only to its own wiki pages: an "Alice" there is not
     *  The Starlight Express's Alice. AMV episodes link to every page, as before. */
    boolean linkable(String epId, String pageId) {
        if (epId == null || !epId.contains("unputdownable")) return true;
        if (guide == null) try { guide = new org.json.JSONObject(new String(Episode.read(getAssets().open("player.json")), "UTF-8")); } catch (Exception x) { guide = new org.json.JSONObject(); }
        org.json.JSONObject g = guide.optJSONObject(epId);
        if (g == null) return false;
        for (String k : new String[]{"people", "places", "things", "stories"}) {
            org.json.JSONArray a = g.optJSONArray(k);
            for (int i = 0; a != null && i < a.length(); i++) {
                Object x = a.opt(i);
                String id = x instanceof org.json.JSONArray ? ((org.json.JSONArray) x).optString(0) : x instanceof org.json.JSONObject ? ((org.json.JSONObject) x).optString("id") : "";
                if (pageId.equals(id)) return true;
            }
        }
        return false;
    }

    /** The paragraph with each wiki name (first time it appears in the paragraph) marked as a link. */
    CharSequence linked(CharSequence text) {
        android.text.SpannableStringBuilder sb = new android.text.SpannableStringBuilder(text);
        java.util.regex.Matcher m = linkPattern().matcher(sb.toString());
        java.util.Set<String> done = new java.util.HashSet<>();
        String s = sb.toString();
        while (m.find()) {
            String id = linkId(m.group(1), scriptFor);
            if (id == null || done.contains(id) || !linkable(scriptFor, id) || partOfLongerName(s, m.start(1), m.end(1))) continue;
            done.add(id);
            sb.setSpan(new WikiLink(id), m.start(1), m.end(1), android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        return sb;
    }

    /** A one-word name that is really part of someone else's longer name ("Henry" in "Henry David Thoreau", "Harry" in
     *  "Harry Potter", "Theza" in "Aufia Palisades Theza") isn't a link. A capital that only starts a sentence doesn't count. */
    boolean partOfLongerName(String s, int a, int b) {
        if (s.substring(a, b).contains(" ")) return false;
        String id = linkIds.get(s.substring(a, b));
        java.util.regex.Matcher nx = java.util.regex.Pattern.compile("^ ([A-Z][\\w'’-]*)").matcher(s.substring(b, Math.min(s.length(), b + 40)));
        if (nx.find()) return !samePage(id, nx.group(1));    // "Smoke Alistair" is Alistair Smoke himself
        String before = s.substring(Math.max(0, a - 40), a);
        java.util.regex.Matcher p = java.util.regex.Pattern.compile("([A-Z][\\w'’-]*) $").matcher(before);
        if (!p.find()) return false;
        String head = before.substring(0, p.start(1)).trim(), w = p.group(1);
        if (head.isEmpty() || head.matches(".*[.!?\"“:;—]$")) return false;   // the capitalised word before starts a sentence
        // a title, "I", or a name from the stories in front is fine: "Captain Sherwin", "I'm Carl", "Two-Bit Carl"
        return !(TITLES.contains(w) || w.startsWith("I'") || w.startsWith("I’") || w.equals("I") || linkIds.containsKey(w) || samePage(id, w));
    }
    /** The word is part of one of this page's own names ("Anne" for Anne Sylvie). */
    boolean samePage(String id, String word) {
        for (java.util.Map.Entry<String, String> e : linkIds.entrySet())
            if (e.getValue().equals(id) && java.util.Arrays.asList(e.getKey().split("[ -]")).contains(word)) return true;
        return false;
    }
    static final java.util.Set<String> TITLES = new java.util.HashSet<>(java.util.Arrays.asList("Captain", "Detective", "Inspector",
            "Officer", "Dr", "Doctor", "Mr", "Mrs", "Miss", "Ms", "Old", "Young", "Little", "Dear", "Uncle", "Aunt", "Sir", "Lady",
            "Lord", "Professor", "Father", "Brother", "Sister", "Chief", "Sergeant", "Judge", "Major", "General", "Admiral", "Two-Bit"));

    /** The wiki link under a touch point in a script paragraph, if any. */
    static WikiLink linkAt(TextView tv, float x, float y) {
        if (!(tv.getText() instanceof android.text.Spanned) || tv.getLayout() == null) return null;
        int line = tv.getLayout().getLineForVertical((int) y - tv.getTotalPaddingTop());
        float lx = x - tv.getTotalPaddingLeft();
        if (lx < tv.getLayout().getLineLeft(line) || lx > tv.getLayout().getLineRight(line)) return null;
        int off = tv.getLayout().getOffsetForHorizontal(line, lx);
        WikiLink[] w = ((android.text.Spanned) tv.getText()).getSpans(off, off, WikiLink.class);
        return w.length > 0 ? w[0] : null;
    }

    /** One of the player's row of buttons: a quarter of the row each, one line, text shrinking to fit (9-14 sp). */
    TextView chip(LinearLayout row, String label, View.OnClickListener click) {
        TextView t = text(14, FG);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setGravity(Gravity.CENTER);
        t.setBackground(round(CARD, dp(18)));
        t.setPadding(dp(6), 0, dp(6), 0);
        fit(t, 7, 14);
        if (label != null) t.setText(label);
        if (click != null) t.setOnClickListener(click);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, dp(44), 1f);
        lp.leftMargin = lp.rightMargin = dp(4);
        row.addView(t, lp);
        return t;
    }

    /** Sleep listening: what happens to the music, and whether every episode plays at the same volume. */
    static final String[][] MUSIC_CHOICES = {   // in PlayerService's order: PLAY_ALL, SKIP_ALL, SKIP_SUNG, SKIP_OTHERS
        {"Play all music", "Every song and interlude plays, turned down so it's never louder than Sherwin."},
        {"Skip all music", "Jumps over every song and interlude, straight to the next words."},
        {"Skip the singing", "Instrumental music plays; songs with singing are skipped."},
        {"Keep Sherwin's own songs", "His songs and instrumental music play; other singers are skipped."},
    };
    void soundMenu() {
        android.content.SharedPreferences p = prefs();
        Sheet sh = new Sheet(this, "Sound", "Good for falling asleep: choose what happens when the music comes in.");
        sh.label("MUSIC");
        View[] cards = new View[MUSIC_CHOICES.length];
        int now = p.getInt("music_mode", PlayerService.PLAY_ALL);
        for (int i = 0; i < MUSIC_CHOICES.length; i++) {
            final int k = i;
            TextView[] parts = sh.card(MUSIC_CHOICES[i][0], MUSIC_CHOICES[i][1], i == now, v -> {
                p.edit().putInt("music_mode", k).apply();
                for (int j = 0; j < cards.length; j++) sh.mark(cards[j], j == k);
            });
            cards[i] = (View) parts[0].getParent().getParent();
        }
        TextView note = text(13, DIM);
        note.setText("A skip fades out just after the music starts and fades back in just before Sherwin speaks again.");
        note.setLineSpacing(0, 1.15f);
        note.setPadding(dp(4), 0, dp(4), 0);
        sh.body.addView(note);
        sh.label("VOLUME");
        boolean[] even = {p.getBoolean("even_volume", true)};
        View[] ev = new View[1];
        TextView[] ep = sh.card("Even episode volume", "Every episode plays at the same loudness, so you don't have to reach for the volume between shows.", even[0], v -> {
            even[0] = !even[0];
            p.edit().putBoolean("even_volume", even[0]).apply();
            sh.mark(ev[0], even[0]);
        });
        ev[0] = (View) ep[0].getParent().getParent();
        sh.label("EARBUD BUTTONS");   // in PlayerService's order: BUDS_SEEK, BUDS_SHOWS, BUDS_OFF
        String[][] buds = {{"Skip 30 seconds", "Next jumps 30 s ahead, previous goes back 15 s, so a stray tap costs half a minute, not your place."},
                {"Next or previous episode", "The usual: they change the episode."}, {"Do nothing", "Earbud taps leave the show alone."}};
        View[] bc = new View[buds.length];
        int bn = p.getInt("bud_buttons", PlayerService.BUDS_SEEK);
        for (int i = 0; i < buds.length; i++) {
            final int k = i;
            TextView[] parts = sh.card(buds[i][0], buds[i][1], i == bn, v -> { p.edit().putInt("bud_buttons", k).apply(); for (int j = 0; j < bc.length; j++) sh.mark(bc[j], j == k); });
            bc[i] = (View) parts[0].getParent().getParent();
        }
        TextView bnote = text(13, DIM);
        bnote.setText("For earbuds, headphones and car buttons. The arrows on the lock screen and in the notification always change the episode.");
        bnote.setLineSpacing(0, 1.15f);
        bnote.setPadding(dp(4), 0, dp(4), 0);
        sh.body.addView(bnote);
        sh.aside("Test it", this::soundTest);
        sh.button("Done", true, null);
        sh.dlg.setOnDismissListener(d -> p.edit().putBoolean("sound_off", false).apply());   // a test's "as published" comparison never outlives the test
        sh.show();
    }

    /** Test player: jump straight to the moments worth checking (assets/soundtest.json, from research/make_soundtest.py). */
    void soundTest() {
        org.json.JSONArray spots;
        try { spots = new org.json.JSONArray(new String(Episode.read(getAssets().open("soundtest.json")), "UTF-8")); } catch (Exception x) { return; }
        android.content.SharedPreferences p = prefs();
        Sheet sh = new Sheet(this, "Test the sound", "Tap a moment to jump straight to it.");
        boolean[] off = {p.getBoolean("sound_off", false)};
        View[] oc = new View[1];
        TextView[] op = sh.card("Compare: play as published", "Turns the sound changes off, so you can hear the difference.", off[0], v -> {
            off[0] = !off[0]; p.edit().putBoolean("sound_off", off[0]).apply(); sh.mark(oc[0], off[0]);
        });
        oc[0] = (View) op[0].getParent().getParent();
        String[][] groups = {{"loud", "LOUDEST MOMENTS \u00b7 with \u201cPlay all music\u201d"}, {"skip", "SKIPS \u00b7 with \u201cSkip all music\u201d, from 8 s before"}, {"who", "IS THIS SHERWIN SINGING?"}};
        for (String[] g : groups) {
            boolean any = false;
            for (int i = 0; i < spots.length(); i++) if (g[0].equals(spots.optJSONObject(i).optString("kind"))) any = true;
            if (!any) continue;
            sh.label(g[1]);
            for (int i = 0; i < spots.length(); i++) {
                org.json.JSONObject o = spots.optJSONObject(i);
                if (!g[0].equals(o.optString("kind"))) continue;
                String ans = p.getString("who_" + o.optString("ep") + "_" + o.optInt("block"), null);
                sh.card(o.optString("title"), o.optString("note") + (ans != null ? "  \u00b7  you said: " + ans : ""), false, v -> { sh.dlg.dismiss(); testSpot(o); });
            }
        }
        sh.button("Close", true, null);
        sh.show();
    }

    void testSpot(org.json.JSONObject o) {
        Episode e = null;
        for (Episode x : all) if (x.id.equals(o.optString("ep"))) e = x;
        if (e == null) return;
        String kind = o.optString("kind");
        prefs().edit().putInt("music_mode", "skip".equals(kind) ? PlayerService.SKIP_ALL : PlayerService.PLAY_ALL).apply();
        final List<Episode> q = new ArrayList<>(e.special ? specials : episodes);
        if (!q.contains(e)) q.add(e);
        final Episode ep = e;
        svc(s -> s.playAt(q, q.indexOf(ep), o.optInt("at")));
        openPlayer();
        if ("who".equals(kind)) {
            String key = "who_" + o.optString("ep") + "_" + o.optInt("block");
            Runnable[] runs = new Runnable[3];
            String[] said = {"not sure", "not Sherwin", "Sherwin"};
            for (int i = 0; i < 3; i++) { final String a = said[i]; runs[i] = () -> { prefs().edit().putString(key, a).apply(); exportWho(); }; }
            Sheet.tell(this, "Is this Sherwin singing?", o.optString("title") + "\n\nListen, then answer. The music keeps playing.",
                    new String[]{"Not sure", "Someone else", "Sherwin"}, runs);
        }
    }

    /** Your singer answers, for the PC to pull: Android/data/<app>/files/sound_answers.json */
    void exportWho() {
        try {
            org.json.JSONObject out = new org.json.JSONObject();
            for (java.util.Map.Entry<String, ?> en : prefs().getAll().entrySet())
                if (en.getKey().startsWith("who_")) out.put(en.getKey().substring(4), en.getValue());
            java.io.File f = new java.io.File(getExternalFilesDir(null), "sound_answers.json");
            try (java.io.FileOutputStream w = new java.io.FileOutputStream(f)) { w.write(out.toString(1).getBytes("UTF-8")); }
        } catch (Exception ignored) {}
    }

    /** A play link in the wiki: that episode at that second (or where you left off), the wiki stays open. */
    void playFromWiki(android.net.Uri u) {
        String id = u.getQueryParameter("ep"), t = u.getQueryParameter("t");
        Episode e = null;
        for (Episode x : all) if (x.id.equals(id)) e = x;
        if (e == null) return;
        final Episode ep = e;
        final List<Episode> q = new ArrayList<>(e.special ? specials : episodes);
        if (!q.contains(e)) q.add(e);
        if (t != null) { int sec = Integer.parseInt(t); svc(s -> s.playAt(q, q.indexOf(ep), sec)); }
        else svc(s -> s.play(q, q.indexOf(ep)));
        android.widget.Toast.makeText(this, "Playing " + e.label() + (t != null ? " from " + Episode.clock(Integer.parseInt(t)) : ""), android.widget.Toast.LENGTH_SHORT).show();
    }

    /** Open the wiki at a page ("" = main page, "amv-14" = that episode). From the player or the script, Back comes back to it. */
    void openWiki(String page) {
        boolean inScript = script.getVisibility() == View.VISIBLE, inPlayer = player.getVisibility() == View.VISIBLE;
        playerReturn = inScript ? 2 : inPlayer ? 1 : 0;
        if (playerReturn > 0) { returnSection = section; script.setVisibility(View.GONE); player.setVisibility(View.GONE); }
        boolean fromListen = section == LISTEN;
        showSection(WIKI);
        int idx = wikiGo(page, null);
        if (fromListen || playerReturn > 0) wikiBase = idx;
        refresh();
    }

    /** The published music credits for a show (assets/music.json, built from the wiki's data). */
    List<String[]> songsFor(Episode e) {
        if (music == null) {
            music = new java.util.HashMap<>();
            try (java.io.InputStream in = getAssets().open("music.json")) {
                org.json.JSONObject o = new org.json.JSONObject(new String(Episode.read(in), "UTF-8"));
                for (java.util.Iterator<String> it = o.keys(); it.hasNext(); ) {
                    String k = it.next(); org.json.JSONArray a = o.getJSONArray(k); List<String[]> l = new ArrayList<>();
                    for (int i = 0; i < a.length(); i++) { org.json.JSONArray t = a.getJSONArray(i); l.add(new String[]{t.getString(0), t.isNull(1) ? null : t.getString(1), t.optString(3, "music")}); }
                    music.put(k, l);
                }
            } catch (Exception ignored) {}
        }
        List<String[]> l = music.get(e.id);
        return l == null ? new ArrayList<>() : l;
    }

    // ---- the script: every word, following along as it plays ----
    void buildScript() {
        script = new FrameLayout(this);
        script.setBackgroundColor(BG);
        script.setClickable(true); script.setFocusable(false);
        LinearLayout c = column();
        script.addView(c, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout bar = new LinearLayout(this);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(16), dp(8), dp(16), dp(4));
        TextView down = button("⌄", 36, v -> closeScript());
        down.setPadding(0, 0, 0, 0);
        down.setIncludeFontPadding(false);
        down.setContentDescription("Close script");
        bar.addView(down, new LinearLayout.LayoutParams(dp(48), -2));
        LinearLayout tt = column();
        TextView lab = text(11, DIM);
        lab.setText("SCRIPT");
        lab.setLetterSpacing(0.18f);
        lab.setTypeface(MONO_B);
        sTitle = text(16, FG);
        sTitle.setTypeface(SERIF_B);
        oneLine(sTitle);
        tt.addView(lab); tt.addView(sTitle);
        bar.addView(tt, new LinearLayout.LayoutParams(0, -2, 1));
        c.addView(bar);
        LinearLayout ctl = new LinearLayout(this);   // the player, at the top of the script: back 15, play/pause, forward 30, the time
        ctl.setGravity(Gravity.CENTER_VERTICAL);
        ctl.setPadding(dp(16), dp(2), dp(16), dp(8));
        ctl.addView(sBack = fit(button("↺15", 14, v -> svc(s -> s.seekBy(-15))), 10, 14), new LinearLayout.LayoutParams(dp(46), dp(46)));
        sPlay = text(18, ON_GOLD);
        sPlay.setGravity(Gravity.CENTER);
        sPlay.setBackground(round(ACCENT, dp(23)));
        sPlay.setOnClickListener(v -> { if (reading != null) listenFrom(reading, -1); else playPause(); });
        LinearLayout.LayoutParams spl = new LinearLayout.LayoutParams(dp(46), dp(46));
        spl.setMargins(dp(4), 0, dp(4), 0);
        ctl.addView(sPlay, spl);
        ctl.addView(sFwd = fit(button("30↻", 14, v -> svc(s -> s.seekBy(30))), 10, 14), new LinearLayout.LayoutParams(dp(46), dp(46)));
        sTime = text(13, DIM);
        sTime.setTypeface(MONO_R);
        sTime.setGravity(Gravity.END);
        ctl.addView(sTime, new LinearLayout.LayoutParams(0, -2, 1));
        c.addView(ctl);
        sList = new ListView(this);
        sList.setDivider(null); sList.setItemsCanFocus(true);
        sList.setSelector(pressedOnly());
        sList.setPadding(0, dp(8), 0, dp(120));
        sList.setClipToPadding(false);
        TextView foot = sFoot = text(12, DIM);
        foot.setPadding(dp(24), dp(16), dp(24), dp(16));
        foot.setLineSpacing(0, 1.3f);
        foot.setOnClickListener(v -> { Episode e = shownEp(); if (e != null && Fixer.open(this, e.id) > 0) fixer.show(e.id); });
        sList.addFooterView(foot, null, true);
        sAdapter = new BaseAdapter() {
            public int getCount() { return sText.size(); }
            public Object getItem(int i) { return sText.get(i); }
            public long getItemId(int i) { return i; }
            public View getView(int i, View v, ViewGroup p) {
                LinearLayout r = v instanceof LinearLayout ? (LinearLayout) v : null;
                if (r == null) {
                    r = column();
                    r.setPadding(dp(24), dp(10), dp(24), dp(10));
                    TextView at = text(12, ACCENT), tx = text(17, FG);
                    at.setTypeface(Typeface.DEFAULT_BOLD);
                    tx.setLineSpacing(0, 1.3f);
                    tx.setTypeface(SERIF_R);
                    final TextView tv = tx;
                    tx.setOnTouchListener((tv0, ev) -> {   // a tap on a linked name opens its wiki page; elsewhere seeks as before
                        WikiLink w = linkAt(tv, ev.getX(), ev.getY());
                        if (w == null) return false;
                        if (ev.getAction() == android.view.MotionEvent.ACTION_UP) openWiki(w.id);
                        return true;
                    });
                    r.addView(at); r.addView(tx);
                }
                TextView at = (TextView) r.getChildAt(0), tx = (TextView) r.getChildAt(1);
                at.setText(Episode.clock(sAt.get(i)));
                String t = sText.get(i);
                boolean song = t.startsWith("♪");   // lyrics: italic, set apart from Sherwin's narration
                tx.setText(song ? Fixer.styled(t) : linked(Fixer.styled(t)));   // filled-in words underlined; names link to the wiki
                tx.setTypeface(Typeface.create(SERIF_R, song ? Typeface.ITALIC : Typeface.NORMAL));
                tx.setTextSize(song ? 15 : 17);
                tx.setTextColor(i == sNow ? (song ? 0xFFE0B9A8 : FG) : (song ? 0xFF7A6A60 : 0xFF8A8079));
                at.setTextColor(i == sNow ? ACCENT : 0xFF6E655F);
                r.setBackground(i == sNow ? round(CARD, dp(12)) : null);
                return r;
            }
        };
        sList.setAdapter(sAdapter);
        c.addView(sList, new LinearLayout.LayoutParams(-1, 0, 1));
        // a tapped line plays from a second before it: jumping in on the first syllable swallows it (AMV 9 "You're listening")
        sList.setOnItemClickListener((p, v, i, id) -> { if (i < sAt.size() && reading != null) { listenFrom(reading, sAt.get(i)); return; } if (i < sAt.size()) { int ms = Math.max(0, pStart(i) - 1000 - lagMs); svc(s -> { s.seekTo(ms); if (!s.playing()) s.toggle(); }); } });
        sList.setOnTouchListener((v, ev) -> { sTouched = System.currentTimeMillis(); return false; });
        script.setVisibility(View.GONE);
        script.setElevation(dp(16));
        root.addView(script, new FrameLayout.LayoutParams(-1, -1));
    }

    // read-along anchors: each transcript line's second and first three words (assets/scripts/<id>.times)
    int lagMs;   // ms added to the play position before looking up the words (negative: the transcript runs early)
    final List<Integer> lineT = new ArrayList<>(); final List<String> lineW = new ArrayList<>();
    final java.util.Map<Integer, int[][]> paraAnchors = new java.util.HashMap<>();

    /** Where in paragraph i the voice is at posMs: between the transcript lines that start inside it (measured on
     *  four shows: typical lag 0.9 s -> 0.4 s, worst tenth up to 8.6 s -> 2.6 s), else spread evenly. */
    int charAt(int i, int posMs) {
        String text = sText.get(i);
        int t0 = pStart(i), t1 = pEnd(i);
        int[][] pts = paraAnchors.get(i);
        if (pts == null) {
            List<int[]> a = new ArrayList<>();
            a.add(new int[]{0, t0});
            java.util.regex.Matcher m = java.util.regex.Pattern.compile("\\S+").matcher(text);
            List<int[]> tokPos = new ArrayList<>(); List<String> tok = new ArrayList<>();
            while (m.find()) { String w = m.group().toLowerCase().replaceAll("[^a-z0-9]", ""); if (!w.isEmpty()) { tokPos.add(new int[]{m.start()}); tok.add(w); } }
            int k = 0;
            for (int L = 0; L < lineT.size(); L++) {
                int ms = lineT.get(L);
                if (ms <= t0 || ms >= t1) continue;
                String[] want = lineW.get(L).split(" ");
                for (int j = k; j + 2 < tok.size(); j++)
                    if (tok.get(j).equals(want[0]) && tok.get(j + 1).equals(want[1]) && tok.get(j + 2).equals(want[2])) {
                        if (ms > a.get(a.size() - 1)[1]) a.add(new int[]{tokPos.get(j)[0], ms});
                        k = j + 1; break;
                    }
            }
            a.add(new int[]{text.length(), t1});
            pts = a.toArray(new int[0][]);
            paraAnchors.put(i, pts);
        }
        for (int n = 0; n + 1 < pts.length; n++) {
            int c0 = pts[n][0], s0 = pts[n][1], c1 = pts[n + 1][0], s1 = pts[n + 1][1];
            if (posMs <= s1) return c0 + Math.round((c1 - c0) * Math.max(0f, Math.min(1f, (posMs - s0) / (float) Math.max(1, s1 - s0))));
        }
        return text.length();
    }

    static String scriptName(Episode e) { return "scripts/" + Downloads.name(e).replace(".mp3", ".txt"); }

    /** Read the script that came with the app, if this show has one. */
    boolean loadScript(Episode e) {
        if (e.id.equals(scriptFor)) return !sText.isEmpty();
        scriptFor = e.id;
        sAt.clear(); sText.clear(); sNow = -1;
        try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.InputStreamReader(getAssets().open(scriptName(e)), "UTF-8"))) {
            for (String l; (l = r.readLine()) != null; ) {
                int tab = l.indexOf('\t');
                if (tab > 0) { sAt.add(Integer.parseInt(l.substring(0, tab))); sText.add(l.substring(tab + 1)); }
            }
        } catch (Exception ignored) {}
        Fixer.apply(this, e, sAt, sText);
        lineT.clear(); lineW.clear(); paraAnchors.clear();
        try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.InputStreamReader(getAssets().open(scriptName(e).replace(".txt", ".times")), "UTF-8"))) {
            for (String l; (l = r.readLine()) != null; ) { int tab = l.indexOf('\t'); if (tab > 0) { lineT.add(Integer.parseInt(l.substring(0, tab))); lineW.add(l.substring(tab + 1)); } }
        } catch (Exception ignored) {}   // no anchors: the card spreads the paragraph evenly, as before
        lagMs = -450;   // transcript times are whole seconds, cut down: the words come about half a second after them
        try (java.io.InputStream in = getAssets().open("scripts/offsets.json")) {
            org.json.JSONObject o = new org.json.JSONObject(new String(Episode.read(in), "UTF-8"));
            lagMs = o.optInt(e.id, o.optInt("_default", lagMs));
        } catch (Exception ignored) {}
        sSpan.clear();   // exact times heard from the audio: no lag to correct; a paragraph not heard keeps its estimate
        try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.InputStreamReader(getAssets().open(scriptName(e).replace(".txt", ".sync")), "UTF-8"))) {
            for (String l; (l = r.readLine()) != null; ) { String[] p = l.split("\t"); if (p.length == 2) sSpan.add(new int[]{Integer.parseInt(p[0]), Integer.parseInt(p[1])}); }
            if (sSpan.size() != sText.size()) sSpan.clear();
            for (int i = 0; i < sSpan.size(); i++) if (sSpan.get(i)[0] < 0) sSpan.get(i)[0] = Math.max(sAt.get(i) * 1000 + 450, i > 0 ? sSpan.get(i - 1)[0] : 0);
            for (int i = 0; i < sSpan.size(); i++) if (sSpan.get(i)[1] < 0) sSpan.get(i)[1] = i + 1 < sSpan.size() ? sSpan.get(i + 1)[0] : sSpan.get(i)[0] + 60000;
            if (!sSpan.isEmpty()) lagMs = 0;
        } catch (Exception ignored) { sSpan.clear(); }
        sAdapter.notifyDataSetChanged();
        return !sText.isEmpty();
    }

    void openScript() {
        reading = null; readingUi();
        Episode now = shownEp();
        if (now == null) return;
        if (!loadScript(now)) { toast("There's no script for this show yet."); return; }
        sTitle.setText(now.label());
        int gaps = Fixer.open(this, now.id);
        android.text.SpannableStringBuilder fb = new android.text.SpannableStringBuilder("Transcribed from the audio, so a few words may be off. Tap a paragraph to listen from there.");
        if (gaps > 0) {
            fb.append("\n\n");
            int a0 = fb.length();
            fb.append(gaps == 1 ? "1 spot here nobody could make out. Help fill it in  ›" : gaps + " spots here nobody could make out (…). Help fill them in  ›");
            fb.setSpan(new android.text.style.ForegroundColorSpan(ACCENT), a0, fb.length(), 0);
            fb.setSpan(new android.text.style.StyleSpan(Typeface.BOLD), a0, fb.length(), 0);
        }
        sFoot.setText(fb);
        script.setVisibility(View.VISIBLE);
        applyLayout();
        sTouched = 0; sNow = -1;
        refresh();
    }

    void closeScript() { reading = null; readingUi(); script.setVisibility(View.GONE); applyLayout(); }

    // ---- Read the script: any show's script, without playing it ----
    Episode reading;   // the show the script page is showing when it isn't the one in the player (null: following the player)
    View sBack, sFwd;   // the script page's -15 / +30: hidden while reading, as they'd move the show in the player
    void readingUi() { int v = reading == null ? View.VISIBLE : View.GONE; if (sBack != null) { sBack.setVisibility(v); sFwd.setVisibility(v); } }

    boolean hasScript(Episode e) { try { getAssets().open(scriptName(e)).close(); return true; } catch (Exception x) { return false; } }

    void readScript(Episode e) {
        Episode now = shownEp();
        if (now != null && now.id.equals(e.id)) { openScript(); return; }   // the show in the player: the usual read-along
        if (!loadScript(e)) { toast("There's no script for this show yet."); return; }
        reading = e;
        sTitle.setText(e.label());
        sFoot.setText("Transcribed from the audio, so a few words may be off. Tap a paragraph to listen from there.");
        script.setVisibility(View.VISIBLE);
        applyLayout();
        sTouched = 0; sNow = -1;
        sAdapter.notifyDataSetChanged();
        sList.setSelection(0);
        sPlay.setText("▶"); sPlay.setContentDescription("Listen from the start");
        sTime.setText("Reading");
        readingUi();
    }

    /** Leave reading for listening: play the show from a paragraph (sec), or from where it was (-1). */
    void listenFrom(Episode e, int sec) {
        reading = null; readingUi();
        final List<Episode> q = new ArrayList<>(e.special ? specials : episodes);
        if (!q.contains(e)) q.add(e);
        if (sec >= 0) svc(s -> s.playAt(q, q.indexOf(e), sec)); else svc(s -> s.play(q, q.indexOf(e)));
    }

    /** Highlight the paragraph being read, and keep it in view unless the reader is scrolling around. */
    void followScript(int posMs) {
        int p = paraAt(posMs), i = inGap(p, posMs) ? -2 : p;   // -2: between paragraphs (music), none lit
        if (i == sNow) return;
        boolean first = sNow == -1;
        sNow = i;
        sAdapter.notifyDataSetChanged();
        if (i >= 0 && System.currentTimeMillis() - sTouched > 6000) {
            if (first) sList.setSelectionFromTop(i, dp(80)); else sList.smoothScrollToPositionFromTop(i, dp(80), 400);
        }
    }

    /** Who's here now: chips for the wiki pages named in the paragraph being read and the one before it, newest first. */
    void whosHere(Episode e, int posMs) {
        if (hereRow == null) return;
        int i = -1;
        if (e.id.equals(scriptFor)) i = paraAt(posMs);
        String key = e.id + "#" + i;
        if (key.equals(hereKey)) return;
        hereKey = key;
        java.util.LinkedHashMap<String, String> found = new java.util.LinkedHashMap<>();   // page id -> name as said
        for (int k = i; k >= Math.max(0, i - 1) && i >= 0; k--) {
            String t = sText.get(k);
            if (t.startsWith("♪")) continue;   // song lyrics
            java.util.regex.Matcher m = linkPattern().matcher(t);
            java.util.List<String[]> inPara = new ArrayList<>();
            while (m.find()) { String id = linkId(m.group(1), e.id); if (id != null && linkable(e.id, id) && !partOfLongerName(t, m.start(1), m.end(1))) inPara.add(new String[]{id, m.group(1)}); }
            for (int q = inPara.size() - 1; q >= 0; q--) if (!found.containsKey(inPara.get(q)[0])) found.put(inPara.get(q)[0], inPara.get(q)[1]);   // latest mention first
        }
        hereRow.removeAllViews();
        int n = 0;
        for (java.util.Map.Entry<String, String> f : found.entrySet()) {
            if (n++ == 8) break;
            TextView chip = text(14, FG);
            String full = linkNames.get(f.getKey());
            chip.setText(full != null ? full : f.getValue());
            chip.setTypeface(Typeface.DEFAULT_BOLD);
            chip.setSingleLine(true);
            chip.setGravity(Gravity.CENTER);
            chip.setPadding(dp(14), 0, dp(14), 0);
            chip.setMinHeight(dp(40));
            chip.setBackground(round(0x26E8A33D, dp(20)));
            chip.setContentDescription(f.getValue() + ", open in the wiki");
            final String id = f.getKey();
            chip.setOnClickListener(v -> openWiki(id));
            hereRow.addView(chip, new ViewGroup.LayoutParams(-2, dp(40)));
            if (n == 1 && !"".equals(hereKey)) chip.animate().alpha(1f).setDuration(200);
        }
        hereLabel.setVisibility(n > 0 ? View.VISIBLE : View.GONE);
    }

    void openPlayer() { player.setVisibility(View.VISIBLE); refresh(); applyLayout(); }

    boolean dev() { return prefs().getBoolean("dev", false); }

    // ---- hidden features: found by listening (Stalwart, the numbers station, the Bellwether postcards) ----
    boolean has(String k) { return prefs().getBoolean("secret_" + k, false); }
    Episode ep(String id) { for (Episode e : all) if (e.id.equals(id)) return e; return null; }
    boolean heardId(String id) { Episode e = ep(id); return e != null && heard(e); }

    /** What the wiki should know: "stalwart:3,member:217,numbers,post:1,post:2". */
    String secretsStr() {
        List<String> o = new ArrayList<>();
        int rank = heardId("amv:12") ? 3 : heardId("amv:6") ? 2 : heardId("amv:4") ? 1 : 0;
        if (rank > 0) { o.add("stalwart:" + rank); o.add("member:" + member()); }
        if (has("numbers")) o.add("numbers");
        for (int i = 1; i <= 7; i++) if (has("post" + i)) o.add("post:" + i);
        long door = doorOpensAt(); if (door > 0) o.add("door:" + door / 1000);
        String xmas = prefs().getString("christmas_years", ""); if (!xmas.isEmpty()) o.add("christmas:" + xmas);
        if (has("admiral")) o.add("admiral:" + member());
        return TextUtils.join(",", o);
    }

    /** Yours for good: three digits, made once (never 34, which was Kevin Kobasic's). */
    int member() {
        int m = prefs().getInt("member", 0);
        if (m == 0) { java.util.Random r = new java.util.Random(); do m = 100 + r.nextInt(900); while (m == 34); prefs().edit().putInt("member", m).apply(); }
        return m;
    }

    /** After anything is heard: any rank or postcard newly earned arrives, one reveal at a time. */
    void checkSecrets() {
        if (isFinishing() || all.isEmpty()) return;
        if (player.getVisibility() == View.VISIBLE || script.getVisibility() == View.VISIBLE) return;   // never over someone listening: it arrives when the player closes
        String[] ranks = {"amv:4", "amv:6", "amv:12"};
        int earned = 0;
        for (int r = 0; r < 3; r++) if (heardId(ranks[r]) && !has("rank" + (r + 1))) earned = r + 1;
        if (earned > 0) {
            for (int r = 1; r <= earned; r++) prefs().edit().putBoolean("secret_rank" + r, true).apply();
            prefs().edit().putBoolean("secret_stalwart", true).apply();
            revealStalwart(earned);
            return;
        }
        for (int i = 1; i <= 7; i++) if (heardId("amv:thebellwetherdispatch" + i) && !has("post" + i)) {
            prefs().edit().putBoolean("secret_post" + i, true).apply();
            revealPostcard(i);
            return;
        }
        long door = doorOpensAt();
        if (door > 0 && !prefs().getBoolean("door_told", false)) { prefs().edit().putBoolean("door_told", true).apply(); revealDoor(false); return; }
        if (door > 0 && System.currentTimeMillis() >= door && !prefs().getBoolean("door_told_open", false)) { prefs().edit().putBoolean("door_told_open", true).apply(); revealDoor(true); return; }
        if (heardId("amv:60") && !has("admiral")) { prefs().edit().putBoolean("secret_admiral", true).apply(); revealAdmiral(); }
    }

    // ---- Chapter 30: finishing AMV 37 starts a seven-day wait, as Chapter 29 asks; then the door gives way ----
    long doorOpensAt() {
        if (!heardId("amv:37")) return 0;
        long since = prefs().getLong("door_since", 0);
        if (since == 0) { since = System.currentTimeMillis(); prefs().edit().putLong("door_since", since).apply(); }
        return since + 7L * 86400000;
    }
    int doorDaysLeft() { return (int) Math.max(0, Math.ceil((doorOpensAt() - System.currentTimeMillis()) / 86400000.0)); }

    void revealDoor(boolean open) {
        Sheet sh = open ? new Sheet(this, "The door gave way.", "A week has passed, and you still feel inclined. Chapter 30 is open.")
                : new Sheet(this, "A door, a bit too heavy to open.", "Chapter 29 asks you to put the book down, and come back for Chapter 30 only if, a week later, you still feel inclined. It's in the list, after AMV 37.");
        LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-1, -2);
        cl.setMargins(dp(8), dp(14), dp(8), dp(10));
        sh.body.addView(creamCard("THE WAY OF KEIR LOWRY", "Chapter 30", open ? "A Pilgrimage to the Sangre di Cristo" : "A Pilgrimage to the Sangre di Cristo\n" + doorDaysLeft() + " days to go"), cl);
        sh.button("Later", false, null);
        sh.button(open ? "Read Chapter 30" : "Look at the door", true, () -> openWiki("chapter30"));
        sh.show();
    }

    // ---- The Admiral's Lounge: after AMV 60, Barnaby's invitation ----
    void revealAdmiral() {
        Sheet sh = new Sheet(this, "An invitation", "\u201cCome learn the secrets of the Admirals.\u201d Barnaby James, books.");
        LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-1, -2);
        cl.setMargins(dp(8), dp(14), dp(8), dp(10));
        LinearLayout c = creamCard("ADMIRAL'S LOUNGE \u00b7 BOARDING PASS", "No. " + member(), "FLIGHT 19 \u00b7 REAR CABIN DOOR\nClass: Admiral\nShoes and socks off.");
        c.setBackground(round(0xFFF6F1E4, dp(12)));
        c.setRotation(1.2f);
        sh.body.addView(c, cl);
        sh.button("Later", false, null);
        sh.button("Open the door", true, () -> openWiki("admirals"));
        sh.show();
    }

    // ---- Christmas Eve: Steve King's last broadcast, on the night itself (24 Dec, 5 pm to 3 am) ----
    boolean christmasEve() {
        if (dev() && prefs().getBoolean("dev_xmas", false)) return true;
        java.util.Calendar c = java.util.Calendar.getInstance();
        int m = c.get(java.util.Calendar.MONTH), d = c.get(java.util.Calendar.DAY_OF_MONTH), h = c.get(java.util.Calendar.HOUR_OF_DAY);
        return m == java.util.Calendar.DECEMBER && (d == 24 && h >= 17 || d == 25 && h < 3);
    }
    void heardOnAir() {   // remember the year you tuned in on the night
        java.util.Calendar c = java.util.Calendar.getInstance();
        if (c.get(java.util.Calendar.DAY_OF_MONTH) == 25) c.add(java.util.Calendar.DATE, -1);
        String y = String.valueOf(c.get(java.util.Calendar.YEAR)), ys = prefs().getString("christmas_years", "");
        if (!java.util.Arrays.asList(ys.split("\\+")).contains(y)) prefs().edit().putString("christmas_years", ys.isEmpty() ? y : ys + "+" + y).apply();
    }

    /** A cream index card in a sheet: the app's one way of saying you found something. */
    LinearLayout creamCard(String top, String big, String body) {
        LinearLayout c = column();
        c.setPadding(dp(22), dp(18), dp(22), dp(20));
        c.setBackground(Theme.parchment(this, 6));
        c.setElevation(dp(8));
        c.setRotation(-1.2f);
        TextView t = text(11, 0xFF6B6259); t.setText(top); t.setLetterSpacing(0.3f); t.setTypeface(MONO_R); c.addView(t);
        TextView b = text(30, 0xFF2B2622); b.setText(big); b.setTypeface(MONO_B); b.setPadding(0, dp(8), 0, dp(4)); c.addView(b);
        TextView d = text(15, 0xFF2B2622); d.setText(body); d.setTypeface(MONO_R); d.setLineSpacing(0, 1.3f); c.addView(d);
        return c;
    }

    void revealStalwart(int rank) {
        String[] name = {"", "Recruit", "Recorder", "Stalwart"};
        String[] line = {"", "A man with a tape recorder has been asking about you.", "You record what others say, and say nothing yourself.", "The outfit fits. The file is open."};
        boolean first = !prefs().getBoolean("stalwart_told", false);
        prefs().edit().putBoolean("stalwart_told", true).apply();
        Sheet sh = new Sheet(this, first ? "You have been noticed." : "A new rank: " + name[rank], line[rank]);
        LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-1, -2);
        cl.setMargins(dp(8), dp(14), dp(8), dp(10));
        sh.body.addView(creamCard("THE STALWARTS", "No. " + member(), name[rank].toUpperCase() + "\n" + new java.text.SimpleDateFormat("d MMMM yyyy", java.util.Locale.US).format(new java.util.Date())), cl);
        sh.button("Later", false, null);
        sh.button("Open the file", true, () -> openWiki("stalwart"));
        sh.show();
    }

    void revealPostcard(int n) {
        String f = "";
        try { f = new org.json.JSONArray(new String(Episode.read(getAssets().open("postcards.json")), "UTF-8")).getJSONObject(n - 1).getString("forecast"); } catch (Exception ignored) {}   // 2 KB, not the wiki's 2.7 MB
        Sheet sh = new Sheet(this, "A postcard has arrived", "The Bellwether Dispatch, No. " + n + ". " + (n < 7 ? (7 - n) + " still to come." : "That's all seven."));
        LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-1, -2);
        cl.setMargins(dp(8), dp(14), dp(8), dp(10));
        sh.body.addView(creamCard("THE BELLWETHER DISPATCH \u00b7 No. " + n, "LEMON, N.H.", "FORECAST \u2014 " + f + "\n\u2014 R. Vinegar"), cl);
        sh.button("Later", false, null);
        sh.button(n == 7 ? "Open the post office" : "Open the album", true, () -> openWiki("postcards"));
        sh.show();
    }

    // the numbers station: after AMV 42, once a night between 10 pm and 4 am, the numbers drift across the read-along card
    boolean numbersShowing;
    void maybeNumbers() {
        if (numbersShowing || !heardId("amv:42")) return;
        PlayerService s = PlayerService.current;
        if (s == null || !s.playing()) return;
        java.util.Calendar c = java.util.Calendar.getInstance();
        int h = c.get(java.util.Calendar.HOUR_OF_DAY);
        if (!(h >= 22 || h < 4) && !dev()) return;
        if (h < 4) c.add(java.util.Calendar.DATE, -1);
        String night = c.get(java.util.Calendar.YEAR) + "-" + c.get(java.util.Calendar.DAY_OF_YEAR);
        if (night.equals(prefs().getString("numbers_night", "")) && !dev()) return;
        prefs().edit().putString("numbers_night", night).apply();
        numbersShowing = true;
        final CharSequence was = readAt.getText();
        readAt.setTypeface(MONO_R);
        readAt.setText("4 \u00b7 8 \u00b7 15 \u00b7 16 \u00b7 23 \u00b7 42");
        readAt.setAlpha(0f);
        readAt.animate().alpha(.8f).setDuration(1500).start();
        ui.postDelayed(() -> readAt.animate().alpha(0f).setDuration(1500).withEndAction(() -> {
            readAt.setTypeface(Typeface.DEFAULT); readAt.setText(was); readAt.setAlpha(1f); numbersShowing = false; readKey = "";
        }).start(), 8000);
    }

    /** Developer mode: every secret, with a switch to unlock or reset it (for testing without listening the whole way). */
    void secretsSheet() {
        Sheet sh = new Sheet(this, "Secrets", "Developer mode. Unlocking marks the episodes that earn it as heard; resetting clears the secret (episodes stay as they are).");
        String[][] items = {{"rank1", "Stalwart: Recruit", "amv:4"}, {"rank2", "Stalwart: Recorder", "amv:6"}, {"rank3", "Stalwart: full member", "amv:12"},
                {"numbers", "The numbers station (map found)", "amv:42"}};
        List<String[]> all7 = new ArrayList<>(java.util.Arrays.asList(items));
        for (int i = 1; i <= 7; i++) all7.add(new String[]{"post" + i, "Bellwether postcard " + i, "amv:thebellwetherdispatch" + i});
        all7.add(new String[]{"admiral", "The Admiral's Lounge", "amv:60"});
        for (String[] it : all7) {
            final String k = it[0], epId = it[2];
            boolean on = has(k);
            View[] card = new View[1];
            TextView[] parts = sh.card(it[1], on ? "Found. Tap to reset." : "Not found. Tap to unlock (marks " + epId.replace("amv:", "") + " heard).", on, v -> {
                boolean now = !has(k);
                android.content.SharedPreferences.Editor ed = prefs().edit().putBoolean("secret_" + k, now);
                if (k.startsWith("rank")) ed.putBoolean("secret_stalwart", now || has("rank1") || has("rank2") || has("rank3"));
                ed.apply();
                if (now) { Episode e = ep(epId); if (e != null) markHeard(e, true); }
                sh.mark(card[0], now);
                rebuildRows();
            });
            card[0] = (View) parts[0].getParent().getParent();
        }
        // test switches for the time-based ones (they act at once; reopen the list to see them)
        sh.card("Chapter 30: open the door now", "Marks AMV 37 heard and backdates the week.", false, v -> { Episode e = ep("amv:37"); if (e != null) markHeard(e, true);
            prefs().edit().putLong("door_since", System.currentTimeMillis() - 8L * 86400000).apply(); rebuildRows(); toast("The door will give way"); });
        sh.card("Chapter 30: start the week now", "Marks AMV 37 heard; the door locks for seven days.", false, v -> { Episode e = ep("amv:37"); if (e != null) markHeard(e, true);
            prefs().edit().putLong("door_since", System.currentTimeMillis()).remove("door_told").remove("door_told_open").apply(); rebuildRows(); toast("Door locked for 7 days"); });
        sh.card("Christmas Eve: pretend it's tonight", prefs().getBoolean("dev_xmas", false) ? "On. Tap to switch off." : "Off. Tap to switch on.", prefs().getBoolean("dev_xmas", false), v -> {
            prefs().edit().putBoolean("dev_xmas", !prefs().getBoolean("dev_xmas", false)).apply(); refresh(); toast(prefs().getBoolean("dev_xmas", false) ? "On the air" : "Off the air"); });
        sh.card("Lost and found: lose a show", "Marks Whisper, Pray, Make Room heard; the first show not heard is left at 12:14, 21 days ago.", false, v -> { Episode w = ep("amv:whisperpraymakeroomlive"); if (w != null) markHeard(w, true);
            Episode x = null; for (Episode e : episodes) if (!heard(e)) { x = e; break; }
            if (x == null) return;
            prefs().edit().putInt("pos_" + x.id, 734000).putLong("seen_" + x.id, System.currentTimeMillis() - 21L * 86400000).remove("lost_gone_" + x.id).apply(); lostKey = ""; rebuildRows(); refresh(); toast(x.label() + " is lost"); });
        sh.aside("Reset all", () -> { android.content.SharedPreferences.Editor ed = prefs().edit();
            for (String key : prefs().getAll().keySet()) if (key.startsWith("secret_") || key.equals("stalwart_told") || key.equals("radio_told") || key.equals("numbers_night") || key.startsWith("door_") || key.equals("christmas_years") || key.startsWith("lost_gone_")) ed.remove(key);
            ed.apply(); toast("All secrets reset"); });
        sh.button("Done", true, null);
        sh.show();
    }

    LinearLayout buildOnAir() {
        LinearLayout c = column();
        c.setPadding(dp(18), dp(16), dp(18), dp(16));
        GradientDrawable bg = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{0xFF3A120F, 0xFF1E0B09});
        bg.setCornerRadius(dp(18)); bg.setStroke(dp(1), 0xFF6A2620);
        c.setBackground(bg);
        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        View dot = new View(this);
        dot.setBackground(round(0xFFFF4A3D, dp(6)));
        top.addView(dot, new LinearLayout.LayoutParams(dp(12), dp(12)));
        android.animation.ObjectAnimator blink = android.animation.ObjectAnimator.ofFloat(dot, "alpha", 1f, .25f);
        blink.setDuration(700); blink.setRepeatMode(android.animation.ValueAnimator.REVERSE); blink.setRepeatCount(android.animation.ValueAnimator.INFINITE); blink.start();
        TextView k = text(12, 0xFFFF6B5E);
        k.setText("  ON AIR  \u00b7  CHRISTMAS EVE");
        k.setTypeface(MONO_B);
        k.setLetterSpacing(0.2f);
        top.addView(k);
        c.addView(top);
        TextView dial = text(12, 0xFF9E6A60);   // the tuning dial, the needle on his frequency
        dial.setTypeface(MONO_R);
        dial.setText("540  \u00b7  600  \u00b7  700  \u2503  900  \u00b7  1200  \u00b7  1600");
        dial.setPadding(0, dp(10), 0, 0);
        c.addView(dial);
        TextView t = text(22, FG);
        t.setTypeface(SERIF_B);
        t.setText("Steve \u201cThe Sledgehammer\u201d King");
        t.setPadding(0, dp(10), 0, 0);
        c.addView(t);
        TextView d = text(14, 0xFFD9B8B0);
        d.setText("His last broadcast, live tonight. Three calls are coming in.");
        d.setPadding(0, dp(4), 0, dp(12));
        c.addView(d);
        TextView go = text(15, ON_GOLD);
        go.setTypeface(Typeface.DEFAULT_BOLD);
        go.setText("\u25b6  Tune in");
        go.setGravity(Gravity.CENTER);
        go.setPadding(dp(18), dp(10), dp(18), dp(10));
        go.setBackground(round(ACCENT, dp(22)));
        LinearLayout.LayoutParams gl = new LinearLayout.LayoutParams(-2, -2);
        c.addView(go, gl);
        View.OnClickListener tune = v -> { Episode w = ep("amv:whisperpraymakeroomlive"); if (w == null) return; heardOnAir(); play(w, specials); };
        go.setOnClickListener(tune); c.setOnClickListener(tune);
        c.setContentDescription("On air, Christmas Eve: Steve King's last broadcast. Tune in.");
        c.setVisibility(View.GONE);
        return c;
    }

    /** The lost and found (after Whisper, Pray, Make Room): shows left halfway and untouched for 14 days. */
    void fillLost() {
        List<Episode> lost = new ArrayList<>();
        PlayerService s = PlayerService.current;
        Episode now = s == null ? null : s.now();
        if (heardId("amv:whisperpraymakeroomlive")) for (Episode e : all) {
            long seen = prefs().getLong("seen_" + e.id, 0);
            if (savedPos(e) > 60000 && !heard(e) && seen > 0 && System.currentTimeMillis() - seen > 14L * 86400000
                    && !prefs().getBoolean("lost_gone_" + e.id, false) && (now == null || !now.id.equals(e.id))) lost.add(e);
        }
        StringBuilder key = new StringBuilder(); for (Episode e : lost) key.append(e.id).append(',');
        if (key.toString().equals(lostKey)) return;
        lostKey = key.toString();
        lostCard.removeAllViews();
        lostCard.setVisibility(lost.isEmpty() ? View.GONE : View.VISIBLE);
        if (lost.isEmpty()) return;
        GradientDrawable bg = round(0xFF1A1D22, dp(18));
        bg.setStroke(dp(1.5f), 0xFF5A4A3E, dp(6), dp(5));   // dashed, like a lost-property shelf label
        lostCard.setBackground(bg);
        lostCard.setPadding(dp(16), dp(14), dp(6), dp(14));
        TextView k = text(11, ACCENT);
        k.setText("THE LOST AND FOUND");
        k.setTypeface(MONO_B);
        k.setLetterSpacing(0.14f);
        lostCard.addView(k);
        TextView q = text(14, DIM);
        q.setText("\u201cThat's where everything ends up.\u201d  \u2014 Steve King");
        q.setTypeface(SERIF_I);
        q.setPadding(0, dp(2), dp(10), dp(10));
        lostCard.addView(q);
        android.widget.HorizontalScrollView hs = new android.widget.HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        LinearLayout row = new LinearLayout(this);
        for (Episode e : lost) {
            LinearLayout tile = column();
            tile.setPadding(0, 0, 0, 0);
            FrameLayout artBox = new FrameLayout(this);
            ImageView iv = art(dp(10));
            images.show(iv, e.art, dp(110));
            artBox.addView(iv, new FrameLayout.LayoutParams(dp(110), dp(110)));
            TextView tag = text(10, 0xFF2B2622);   // a luggage tag
            tag.setTypeface(MONO_B);
            tag.setText("LOST " + Episode.clock(savedPos(e) / 1000));
            tag.setPadding(dp(6), dp(2), dp(6), dp(2));
            tag.setBackground(round(0xFFEFE7D6, dp(3)));
            tag.setRotation(-6f);
            FrameLayout.LayoutParams tl = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.START);
            tl.setMargins(dp(6), 0, 0, dp(8));
            artBox.addView(tag, tl);
            tile.addView(artBox);
            TextView tt = text(13, FG);
            tt.setMaxLines(2); tt.setEllipsize(TextUtils.TruncateAt.END);
            tt.setText(e.label());
            tt.setPadding(0, dp(6), 0, 0);
            tile.addView(tt, new LinearLayout.LayoutParams(dp(110), -2));
            long days = (System.currentTimeMillis() - prefs().getLong("seen_" + e.id, 0)) / 86400000;
            TextView ago = text(12, DIM);
            ago.setText(days < 21 ? days + " days ago" : (days / 7) + " weeks ago");
            tile.addView(ago);
            tile.setOnClickListener(v -> play(e, e.special ? specials : episodes));
            tile.setOnLongClickListener(v -> { ask("Let it go?", "\u201c" + e.label() + "\u201d comes off the shelf. Your place in it is kept.", "Let it go",
                    () -> { prefs().edit().putBoolean("lost_gone_" + e.id, true).apply(); lostKey = ""; fillLost(); }); return true; });
            tile.setContentDescription(e.label() + ", lost at " + Episode.clock(savedPos(e) / 1000) + ". Tap to pick it back up; hold to let it go.");
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(110), -2);
            lp.rightMargin = dp(12);
            row.addView(tile, lp);
        }
        hs.addView(row);
        lostCard.addView(hs);
        TextView hint = text(11, DIM);
        hint.setText("Tap to pick one back up. Hold to let it go.");
        hint.setPadding(0, dp(8), 0, 0);
        lostCard.addView(hint);
    }

    LinearLayout buildWhere() {
        LinearLayout w = column();
        w.setPadding(dp(18), dp(14), dp(18), dp(14));
        w.setBackground(Theme.framed(this));
        w.setPadding(dp(22), dp(18), dp(22), dp(18));
        LinearLayout h = new LinearLayout(this);
        h.setGravity(Gravity.CENTER_VERTICAL);
        TextView k = text(11, PILL_FG);
        k.setText("WHERE WAS I?");
        k.setTypeface(MONO_B);
        k.setLetterSpacing(0.14f);
        h.addView(k);
        whereAt = text(12, DIM);
        whereAt.setPadding(dp(10), 0, 0, 0);
        h.addView(whereAt, new LinearLayout.LayoutParams(0, -2, 1));
        TextView x = text(18, DIM);
        x.setText("\u00d7");
        x.setGravity(Gravity.CENTER);
        x.setContentDescription("Dismiss");
        x.setOnClickListener(v -> w.setVisibility(View.GONE));
        h.addView(x, new LinearLayout.LayoutParams(dp(32), dp(32)));
        w.addView(h);
        whereText = text(16, 0xFFCFC6BC);
        whereText.setTypeface(SERIF_R);
        whereText.setLineSpacing(0, 1.3f);
        whereText.setPadding(0, dp(8), 0, 0);
        w.addView(whereText);
        whereWho = text(13, DIM);
        whereWho.setPadding(0, dp(8), 0, 0);
        w.addView(whereWho);
        LinearLayout b = new LinearLayout(this);
        b.setPadding(0, dp(12), 0, 0);
        TextView pick = text(14, ON_GOLD);
        pick.setText("\u25b6  Pick up here");
        pick.setTypeface(Typeface.DEFAULT_BOLD);
        pick.setGravity(Gravity.CENTER);
        pick.setBackground(round(ACCENT, dp(20)));
        pick.setOnClickListener(v -> { w.setVisibility(View.GONE); resumeShown(0); });
        b.addView(pick, new LinearLayout.LayoutParams(0, dp(40), 1));
        TextView back = text(14, FG);
        back.setText("\u21ba  Last minute again");
        back.setTypeface(Typeface.DEFAULT_BOLD);
        back.setGravity(Gravity.CENTER);
        back.setBackground(outline(LINE));
        back.setOnClickListener(v -> { w.setVisibility(View.GONE); resumeShown(60); });
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(0, dp(40), 1);
        bl.leftMargin = dp(10);
        b.addView(back, bl);
        w.addView(b);
        w.setVisibility(View.GONE);
        return w;
    }

    /** Coming back after a while (12 hours; developer mode: any time): the last of what you heard, in Sherwin's own words. */
    void showWhere(Episode e) {
        whereCard.setVisibility(View.GONE);
        int pos = savedPos(e);
        long seen = prefs().getLong("seen_" + e.id, 0), away = System.currentTimeMillis() - seen;
        if (pos < 20000 || heard(e) || !loadScript(e)) return;
        if (!dev() && (seen == 0 || away < 12L * 3600 * 1000)) return;
        pos += lagMs;
        int i = paraAt(pos);
        // the paragraph you stopped in, cut where you stopped (by time through it), and the one before
        String cur = sText.get(i);
        int cut = charAt(i, pos);
        int end = cur.indexOf(' ', Math.max(0, cut));
        if (end < 0) end = cur.length();
        String before = i > 0 && !sText.get(i - 1).startsWith("\u266a") ? sText.get(i - 1) : "";
        if (before.length() > 260) before = "\u2026" + before.substring(before.length() - 260).replaceFirst("^\\S*\\s", " ");
        android.text.SpannableStringBuilder b = new android.text.SpannableStringBuilder();
        if (!before.isEmpty()) b.append(before).append(" ");
        String last = cur.substring(0, end);
        int lastPhrase = Math.max(Math.max(last.lastIndexOf(". "), last.lastIndexOf(", ")), Math.max(last.lastIndexOf("? "), last.lastIndexOf("! ")));
        int a0 = b.length();
        b.append(last);
        if (end < cur.length()) b.append(" \u2026");
        int hl = a0 + (lastPhrase > 0 ? lastPhrase + 2 : 0);
        b.setSpan(new android.text.style.ForegroundColorSpan(0xFF8C8177), 0, hl, 0);
        b.setSpan(new android.text.style.BackgroundColorSpan(0x33E8A33D), hl, a0 + last.length(), 0);
        b.setSpan(new android.text.style.ForegroundColorSpan(FG), hl, a0 + last.length(), 0);
        whereText.setText(b);
        long h = away / 3600000;
        whereAt.setText(seen == 0 ? "stopped at " + Episode.clock(pos / 1000) : "stopped at " + Episode.clock(pos / 1000) + "  \u00b7  " + (h < 1 ? "earlier today" : h < 24 ? h + (h == 1 ? " hour" : " hours") + " ago" : (h / 24) + (h / 24 == 1 ? " day" : " days") + " ago"));
        // who was there: the wiki names in those two paragraphs
        java.util.LinkedHashSet<String> who = new java.util.LinkedHashSet<>();
        java.util.regex.Matcher m = linkPattern().matcher(before + " " + last);
        while (m.find()) { String id = linkId(m.group(1), e.id); if (id != null && linkable(e.id, id)) { String n = linkNames.get(id); who.add(n != null ? n : m.group(1)); } }
        whereWho.setText(who.isEmpty() ? "" : "With " + TextUtils.join(" \u00b7 ", new ArrayList<>(who).subList(0, Math.min(4, who.size()))));
        whereWho.setVisibility(who.isEmpty() ? View.GONE : View.VISIBLE);
        whereCard.setVisibility(View.VISIBLE);
    }

    /** Play the show on screen from its saved place, `back` seconds earlier. */
    void resumeShown(int back) {
        Episode e = shownEp();
        if (e == null) return;
        int at = Math.max(0, savedPos(e) / 1000 - back);
        PlayerService s = PlayerService.current;
        if (s != null && s.now() != null && s.now().id.equals(e.id) && back == 0) { if (!s.playing()) s.toggle(); return; }
        final List<Episode> q = new ArrayList<>(e.special ? specials : episodes);
        if (!q.contains(e)) q.add(e);
        svc(sv -> sv.playAt(q, q.indexOf(e), at));
    }

    boolean following, posOn, autoLive, wasLandscape; long followSent, posSent;
    /** Open the map following the show on screen: it shows each place as it's named, and the trail so far. */
    void openFollow() {
        Episode e = shownEp();
        if (e == null) return;
        PlayerService s = PlayerService.current;
        int sec = (s != null && s.now() != null && s.now().id.equals(e.id) ? s.pos() : savedPos(e)) / 1000;
        boolean inPlayer = player.getVisibility() == View.VISIBLE;
        playerReturn = inPlayer ? 1 : 0;
        if (inPlayer) { returnSection = section; script.setVisibility(View.GONE); player.setVisibility(View.GONE); }
        showSection(MAP);
        following = true;
        int idx = wikiGo(null, "startFollow(" + org.json.JSONObject.quote(e.id.replace(":", "-")) + "," + sec + ");");
        wikiBase = idx;
        refresh();
    }

    /** The show on screen: the service's, else the one the player last showed. */
    Episode shownEp() { PlayerService s = PlayerService.current; return s != null && s.now() != null ? s.now() : pEp; }

    /** Play or pause; if the service has nothing loaded (Android stopped it while paused), carry on with the show on screen. */
    void playPause() {
        PlayerService s = PlayerService.current;
        if (s != null && s.now() != null) { s.toggle(); return; }
        Episode e = pEp;
        if (e == null) return;
        final List<Episode> q = new ArrayList<>(e.special ? specials : episodes);
        if (!q.contains(e)) q.add(e);
        svc(sv -> sv.play(q, q.indexOf(e)));
    }
    void closePlayer() { player.setVisibility(View.GONE); whereFor = ""; refresh(); applyLayout(); ui.postDelayed(this::checkSecrets, 400); }   // reopening the player looks again

    @Override public void onBackPressed() {
        if (fixer.visible()) fixer.close();
        else if (script.getVisibility() == View.VISIBLE) closeScript();
        else if (player.getVisibility() == View.VISIBLE) closePlayer();
        else if (section != LISTEN) {   // back through the pages read since you came into the wiki, then out to where you came from
            if (curIndex() > wikiBase) wikiView.evaluateJavascript("history.back()", null);   // (WebView's canGoBack() says no to the wiki's #page entries; the page's own history knows them)
            else if (playerReturn > 0) { int r = playerReturn; playerReturn = 0; showSection(returnSection); openPlayer(); if (r == 2) openScript(); }
            else showSection(LISTEN);
        }
        else if (tab != 0) setTab(0);
        else super.onBackPressed();
    }

    /** Everything that follows the player: mini bar, full player, Continue, the rows. */
    void refresh() {
        if (gapsChip != null) {   // only there while something is left to fill
            int g = Fixer.open(this, null);
            gapsChip.setText("✎  Fill the gaps  ·  " + g);
            gapsChip.setVisibility(g > 0 ? View.VISIBLE : View.GONE);
        }
        PlayerService s = PlayerService.current;
        Episode e = s == null ? null : s.now();
        Episode n = next();
        boolean air = christmasEve();
        contCard.setVisibility(n == null || air ? View.GONE : View.VISIBLE);
        onAirCard.setVisibility(air ? View.VISIBLE : View.GONE);
        if (air && e != null && e.id.equals("amv:whisperpraymakeroomlive") && s.playing()) heardOnAir();
        fillLost();
        if (n != null) {
            int at = savedPos(n) / 1000;
            contLabel.setText(at > 0 ? "CONTINUE LISTENING" : heardAny() ? "UP NEXT" : "START HERE");
            contTitle.setText(n.label());
            contSub.setText(at > 0 && n.dur > 0 ? Episode.clock(Math.max(0, n.dur - at)) + " left" : n.dur > 0 ? Episode.clock(n.dur) + "  ·  " + n.desc : n.desc);
            images.show(contArt, n.art, dp(60));
        }
        boolean mini = e != null && player.getVisibility() != View.VISIBLE;
        if (mini != miniShown) { miniShown = mini; layoutBottom(); }
        List<Episode> unf = unfinished();
        contMore.setText(unf.size() + " unfinished  ›");
        contMore.setTextColor(PILL_FG);
        contMore.setContentDescription(unf.size() + " unfinished episodes. Resume one, or clear it back to the start.");
        contMore.setVisibility(unf.isEmpty() ? View.GONE : View.VISIBLE);
        if (e != null) {
            pEp = e;
            boolean on = s.playing();
            int d = s.dur(), p = s.pos();
            if (TV && on != keptOn) { keptOn = on; if (on) getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); else getWindow().clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); }   // TV: no screensaver over the live page while a show plays
            miniTitle.setText(e.label());
            miniSub.setText(on ? "Playing" + (Downloads.local(this, e) != null ? "  ·  offline copy" : "") : d > 0 ? Episode.clock(p / 1000) + " / " + Episode.clock(d / 1000) : "Paused");
            miniPlay.setText(on ? "❚❚" : "▶");
            miniProg.setProgress(d > 0 ? (int) (p * 1000L / d) : 0);
            pPlay.setText(on ? "❚❚" : "▶");
            pPlay.setContentDescription(on ? "Pause" : "Play");
            if (sPlay != null && reading == null) { sPlay.setText(on ? "❚❚" : "▶"); sPlay.setContentDescription(on ? "Pause" : "Play"); sTime.setText(Episode.clock(p / 1000) + (d > 0 ? " / " + Episode.clock(d / 1000) : "")); }
            pTitle.setText(e.title);
            pSub.setText((e.special ? "Special" : "Episode " + e.n) + (day(e).isEmpty() ? "" : "  ·  " + day(e)) + "  ·  " + teller(e));
            pDesc.setText(e.desc.replaceAll("(?i)\\s*(with )?music by:?[\\s\\S]*$", ""));   // the songs get their own list below
            if (!e.id.equals(guideFor)) { guideFor = e.id; fillGuide(e); pPage.scrollTo(0, 0); }
            if (following && wiki.getVisibility() == View.VISIBLE && System.currentTimeMillis() - followSent > 1800) {   // the living map keeps up with the voice
                followSent = System.currentTimeMillis();
                wikiView.evaluateJavascript("typeof followAt=='function'&&followAt(" + org.json.JSONObject.quote(e.id.replace(":", "-")) + "," + (p / 1000) + ")", null);
            }
            // where the show is, every few seconds while it plays and the wiki is open: pages unlock as the script names
            // them even while you read (it was only sent when the app moved the wiki, so links followed inside it went stale)
            boolean live = "live".equals(wikiHash);
            if ((on || live || on != posOn) && wiki.getVisibility() == View.VISIBLE && wikiView.getUrl() != null && (on != posOn || System.currentTimeMillis() - posSent > (live ? 900 : 4000))) {
                posSent = System.currentTimeMillis(); posOn = on;
                wikiView.evaluateJavascript("typeof setPos=='function'&&setPos(" + org.json.JSONObject.quote(atParam()) + "," + posParam() + "," + on + "," + (d / 1000) + ")", null);
            }
            if (on) { if (whereCard.getVisibility() == View.VISIBLE) whereCard.setVisibility(View.GONE); }
            else if (!e.id.equals(whereFor)) { whereFor = e.id; showWhere(e); }
            pStickTitle.setText(e.label());
            pStickTime.setText(Episode.clock(p / 1000) + (d > 0 ? " / " + Episode.clock(d / 1000) : ""));
            pStickPlay.setText(on ? "❚❚" : "▶");
            pStickPlay.setContentDescription(on ? "Pause" : "Play");
            images.show(pStickArt, e.art, dp(42));
            List<String[]> songs = songsFor(e);
            pMusicK.setVisibility(songs.isEmpty() ? View.GONE : View.VISIBLE);
            if (songs.isEmpty()) pMusic.setVisibility(View.GONE);
            else {
                android.text.SpannableStringBuilder b = new android.text.SpannableStringBuilder();
                for (String[] t : songs) {
                    int a0 = b.length(); b.append(t[0]);
                    b.setSpan(new android.text.style.ForegroundColorSpan(FG), a0, b.length(), 0);
                    if (t[1] != null) { b.append("  \u2013  "); int s0 = b.length(); b.append(t[1]); b.setSpan(new android.text.style.StyleSpan(Typeface.ITALIC), s0, b.length(), 0); }
                    b.append("  ›"); b.setSpan(new android.text.style.ForegroundColorSpan(ACCENT), b.length() - 1, b.length(), 0);
                    final String go = t[2];   // the row opens the wiki's music page at this song: lyrics, minutes, listen links
                    b.setSpan(new android.text.style.ClickableSpan() {
                        @Override public void onClick(View v) { openWiki(go); }
                        @Override public void updateDrawState(android.text.TextPaint tp) { }
                    }, a0, b.length(), 0);
                    b.append("\n");
                }
                while (b.length() > 0 && b.charAt(b.length() - 1) == '\n') b.delete(b.length() - 1, b.length());
                pMusic.setText(b);
                pMusic.setVisibility(View.VISIBLE);
            }
            Episode up = s.at + 1 < s.queue.size() ? s.queue.get(s.at + 1) : null;
            pNext.setText(up == null ? "" : "Up next:  " + up.label());
            pNext.setVisibility(up == null ? View.GONE : View.VISIBLE);
            pSpeed.setText((s.speed == (int) s.speed ? String.valueOf((int) s.speed) : String.valueOf(s.speed)) + "×");
            pSpeed.setContentDescription("Speed " + pSpeed.getText() + ". Tap to change.");
            dlButton(pDl, e, Downloads.state(this, e), false);
            readCard.setVisibility((reading != null ? hasScript(e) : loadScript(e)) ? View.VISIBLE : View.GONE);   // (loading the player's script would replace the one being read)
            whosHere(e, p);
            readAlong(e, p);
            if (script.getVisibility() == View.VISIBLE && reading == null) {
                if (!e.id.equals(scriptFor) || sText.isEmpty()) closeScript();   // moved on to a show without one
                else { sTitle.setText(e.label()); followScript(p); }
            }
            images.show(miniArt, e.art, dp(48));
            images.show(bigArt, e.art, dp(420));
            images.show(bgArt, e.art, dp(200));
            if (!dragging) seek.setProgress(d > 0 ? (int) (p * 1000L / d) : 0);
            pAt.setText(Episode.clock(p / 1000));
            pLen.setText(d > 0 ? "-" + Episode.clock(Math.max(0, d - p) / 1000) : "");
        }
        String key = (e == null ? "" : e.id + s.playing()) + "|" + PlayerService.heardCount(this);
        if (!key.equals(shownKey)) { shownKey = key; adapter.notifyDataSetChanged(); ui.post(this::checkSecrets); }
    }

    // ---- what's been heard ----
    android.content.SharedPreferences prefs() { return getSharedPreferences("amv", MODE_PRIVATE); }
    boolean heard(Episode e) { return prefs().getBoolean("done_" + e.id, false); }
    int savedPos(Episode e) { return prefs().getInt("pos_" + e.id, 0); }
    boolean heardAny() { for (Episode e : all) if (heard(e) || savedPos(e) > 0) return true; return false; }

    /** Continue: the last one left halfway, else the first episode not heard. */
    Episode next() {
        String last = prefs().getString("last", "");
        for (Episode e : all) if (e.id.equals(last) && savedPos(e) > 0) return e;
        for (Episode e : episodes) if (!heard(e)) return e;
        return episodes.isEmpty() ? null : episodes.get(0);
    }

    /** Play e; the shows after it in `from` follow on (so from the Downloaded tab, only downloaded ones). */
    /** The playing notification (pause / skip) and download progress need this on Android 13+. */
    void askNotify() {
        if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != android.content.pm.PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 1);
    }

    void play(Episode e, List<Episode> from) { play(e, from, true); }

    void play(Episode e, List<Episode> from, boolean openFull) {
        askNotify();
        final List<Episode> q = new ArrayList<>(from.contains(e) ? from : e.special ? specials : episodes);
        svc(s -> s.play(q, q.indexOf(e)));
        if (TV) { ui.postDelayed(() -> openWiki("live"), 300); return; }   // TV: the live page (the line, who's named, where), made for the sofa
        if (openFull) openPlayer();
        else { refresh(); hintOnce(); }
    }

    /** The first time, say where downloading went. */
    void hintOnce() {
        if (prefs().getBoolean("hint_longpress", false)) return;
        prefs().edit().putBoolean("hint_longpress", true).apply();
        Toast.makeText(this, "Tip: press and hold an episode to download it, or a whole story.", Toast.LENGTH_LONG).show();
    }

    // ---- the sheet: everything you can do with one episode ----
    void sheet(Episode e, List<Episode> from) {
        android.app.Dialog dlg = new android.app.Dialog(this);
        LinearLayout c = sheetBody();
        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setPadding(dp(12), 0, dp(12), dp(12));
        ImageView iv = art(dp(8));
        images.show(iv, e.art, dp(52));
        head.addView(iv, new LinearLayout.LayoutParams(dp(52), dp(52)));
        LinearLayout ht = column();
        ht.setPadding(dp(14), 0, 0, 0);
        TextView tt = text(16, FG);
        tt.setTypeface(Typeface.DEFAULT_BOLD);
        tt.setMaxLines(2);
        tt.setEllipsize(TextUtils.TruncateAt.END);
        tt.setText(e.label());
        TextView sub = text(13, DIM);
        List<String> m = new ArrayList<>();
        if (e.dur > 0) m.add(Episode.clock(e.dur));
        if (arcLabel.containsKey(e.id)) m.add(arcLabel.get(e.id));
        if (heard(e)) m.add("played");
        sub.setText(TextUtils.join("  \u00b7  ", m));
        ht.addView(tt); ht.addView(sub);
        head.addView(ht, new LinearLayout.LayoutParams(0, -2, 1));
        c.addView(head);
        View line = new View(this);
        line.setBackgroundColor(LINE);
        c.addView(line, new LinearLayout.LayoutParams(-1, 1));

        int at = savedPos(e) / 1000;
        boolean heard = heard(e);
        action(dlg, c, "\u25b6", at > 0 && !heard ? "Resume" : "Play", at > 0 && !heard ? "From " + Episode.clock(at) : null, true, () -> play(e, from));
        if (at > 0 && !heard)
            action(dlg, c, "\u21ba", "Back to the start", "Clears your place at " + Episode.clock(at), true, () -> { clearProgress(e); toast("\u201c" + e.label() + "\u201d is back at the start"); rebuildRows(); });
        if (hasScript(e))   // read it without the audio
            action(dlg, c, "\u2261", "Read the script", heard ? null : "Spoilers: you haven't heard it yet", true, () -> readScript(e));
        int st = Downloads.state(this, e);
        if (st == Downloads.NONE)
            action(dlg, c, "\u2193", "Download episode", "Keep it on this phone to listen offline", true, () -> { askNotify(); Downloads.start(this, e); rebuildRows(); });
        else if (st == Downloads.DONE) {
            java.io.File f = Downloads.local(this, e);
            action(dlg, c, "\u2715", "Remove download", "Frees " + Downloads.size(f == null ? 0 : f.length()) + "; it will stream again", true, () -> { Downloads.delete(this, e); rebuildRows(); });
        } else
            action(dlg, c, "\u25a0", "Stop downloading", "Downloading \u2014 " + st + "%", true, () -> { Downloads.delete(this, e); rebuildRows(); });
        for (Arc a : arcs) if (a.parts.contains(e)) storyAction(dlg, c, a);
        action(dlg, c, "\u2713", heard ? "Mark as not heard" : "Mark as heard", null, true, () -> { markHeard(e, !heard); rebuildRows(); });
        action(dlg, c, "\u2630", "About this episode in the wiki", null, true, () -> openWiki(e.id.replace(":", "-")));
        showSheet(dlg, c);
    }

    /** A story heading's download button: download what isn't yet, or (all there) remove them. */
    void storyDownloads(String name, List<Episode> eps) {
        List<Episode> left = new ArrayList<>(); long bytes = 0; int busy = 0;
        for (Episode e : eps) {
            int st = Downloads.state(this, e);
            if (st == Downloads.DONE) { java.io.File f = Downloads.local(this, e); if (f != null) bytes += f.length(); }
            else if (st == Downloads.NONE) left.add(e); else busy++;
        }
        final long b = bytes;
        if (left.isEmpty() && busy == 0)
            ask("Remove “" + name + "” downloads?", eps.size() + " shows will stream from the internet again. Frees " + Downloads.size(b) + ".", "Remove",
                    () -> { for (Episode e : eps) Downloads.delete(this, e); rebuildRows(); });
        else if (left.isEmpty())
            ask("Stop downloading “" + name + "”?", busy + " still downloading.", "Stop", () -> { for (Episode e : eps) if (Downloads.state(this, e) != Downloads.DONE) Downloads.delete(this, e); rebuildRows(); });
        else
            ask("Download “" + name + "”?", left.size() + (left.size() == 1 ? " show" : " shows") + (left.size() < eps.size() ? " not yet on this phone" : "")
                    + ", for listening without internet. Roughly 15-40 MB each, so Wi-Fi is best.", "Download",
                    () -> { askNotify(); Downloads.startAll(this, left); toast("Downloading “" + name + "”"); rebuildRows(); });
    }

    /** Everything downloaded, with the space it takes: tap one to remove it, or remove them all. */
    void downloadsSheet() {
        android.app.Dialog dlg = new android.app.Dialog(this);
        LinearLayout c = sheetBody();
        List<Episode> got = new ArrayList<>(); long bytes = 0;
        for (Episode e : all) if (Downloads.state(this, e) != Downloads.NONE) { got.add(e); java.io.File f = Downloads.local(this, e); if (f != null) bytes += f.length(); }
        TextView t = text(17, FG);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setText("On this phone");
        t.setPadding(dp(12), 0, dp(12), dp(2));
        c.addView(t);
        TextView sub = text(13, DIM);
        sub.setText(got.size() + (got.size() == 1 ? " show" : " shows") + "  ·  " + Downloads.size(bytes) + ". Tap one to remove it.");
        sub.setPadding(dp(12), 0, dp(12), dp(10));
        c.addView(sub);
        for (Episode e : got) {
            int st = Downloads.state(this, e);
            java.io.File f = Downloads.local(this, e);
            action(dlg, c, st == Downloads.DONE ? "✓" : "↓", e.label(), st == Downloads.DONE ? Downloads.size(f == null ? 0 : f.length()) : "Downloading " + st + "%", true,
                    () -> { Downloads.delete(this, e); rebuildRows(); });
        }
        final long b = bytes;
        action(dlg, c, "✕", "Remove all downloads", "Frees " + Downloads.size(b), true,
                () -> ask("Remove all downloads?", "Frees " + Downloads.size(b) + ". You can download them again any time.", "Remove all",
                        () -> { for (Episode e : all) Downloads.delete(this, e); rebuildRows(); }));
        showSheet(dlg, c);
    }

    /** "Download <story>" for every story the episode is part of. */
    void storyAction(android.app.Dialog dlg, LinearLayout c, Arc a) {
        int done = 0, busy = 0;
        long bytes = 0;
        for (Episode p : a.parts) {
            int st = Downloads.state(this, p);
            if (st == Downloads.DONE) { done++; java.io.File f = Downloads.local(this, p); if (f != null) bytes += f.length(); }
            else if (st != Downloads.NONE) busy++;
        }
        int n = a.parts.size();
        String name = a.name.replaceAll(" \\(a (First|Second) Account chapter\\)", "");
        if (done == n) {
            final long b = bytes;
            action(dlg, c, "\u2715", "Remove \u201c" + name + "\u201d downloads", n + " episodes \u00b7 frees " + Downloads.size(b), true,
                    () -> ask("Remove " + n + " downloads?", "\u201c" + name + "\u201d will stream from the internet again. Frees " + Downloads.size(b) + ".", "Remove",
                            () -> { for (Episode p : a.parts) Downloads.delete(this, p); rebuildRows(); }));
        } else {
            String detail = n + " episodes" + (done > 0 ? " \u00b7 " + done + " already downloaded" : "") + (busy > 0 ? " \u00b7 " + busy + " downloading" : "");
            action(dlg, c, "\u2913", "Download \u201c" + name + "\u201d", detail, true,
                    () -> { askNotify(); Downloads.startAll(this, a.parts); toast("Downloading \u201c" + name + "\u201d"); rebuildRows(); });
        }
    }

    void action(android.app.Dialog dlg, LinearLayout c, String icon, String label, String sub, boolean enabled, Runnable run) {
        LinearLayout r = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL);
        r.setPadding(dp(12), dp(10), dp(12), dp(10));
        r.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), null, round(Color.WHITE, dp(12))));
        TextView ic = text(16, ACCENT);
        ic.setGravity(Gravity.CENTER);
        ic.setText(icon);
        ic.setBackground(round(CARD, dp(18)));
        r.addView(ic, new LinearLayout.LayoutParams(dp(36), dp(36)));
        LinearLayout t = column();
        t.setPadding(dp(14), 0, 0, 0);
        TextView l = text(15, enabled ? FG : DIM);
        l.setText(label);
        t.addView(l);
        if (sub != null) { TextView s2 = text(12, DIM); s2.setText(sub); t.addView(s2); }
        r.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
        if (enabled) r.setOnClickListener(v -> { dlg.dismiss(); run.run(); });
        c.addView(r, new LinearLayout.LayoutParams(-1, -2));
    }

    /** Shows started and not finished: the one you're on first, then in show order. */
    List<Episode> unfinished() {
        List<Episode> u = new ArrayList<>();
        String last = prefs().getString("last", "");
        for (Episode e : all) if (!heard(e) && savedPos(e) > 0) { if (e.id.equals(last)) u.add(0, e); else u.add(e); }
        return u;
    }

    /** Forget where you stopped: the show starts from the beginning next time (and now, if it's the one loaded). */
    void clearProgress(Episode e) {
        PlayerService s = PlayerService.current;
        if (s != null && s.now() != null && s.now().id.equals(e.id)) s.seekTo(0);
        prefs().edit().remove("pos_" + e.id).apply();   // after the seek, whose save could write the old place back
    }

    /** Everything you've started: tap to resume, ↺ to clear one back to the start (with Undo), or clear them all. */
    void unfinishedSheet() {
        List<Episode> u = unfinished();
        if (u.isEmpty()) return;
        android.app.Dialog dlg = new android.app.Dialog(this);
        LinearLayout c = sheetBody();
        TextView h = text(20, FG);
        h.setTypeface(SERIF_B);
        h.setText("Unfinished");
        h.setPadding(dp(12), 0, dp(12), dp(2));
        c.addView(h);
        TextView sub = text(13, DIM);
        sub.setText("Shows you started. Tap one to pick it up, or ↺ to send it back to the start.");
        sub.setPadding(dp(12), 0, dp(12), dp(10));
        c.addView(sub);
        LinearLayout rowsBox = column();
        for (Episode e : u) rowsBox.addView(unfinishedRow(dlg, e));
        ScrollView sv = new ScrollView(this);
        sv.addView(rowsBox);
        int maxH = (int) (getResources().getDisplayMetrics().heightPixels * 0.55);
        c.addView(sv, new LinearLayout.LayoutParams(-1, u.size() > 5 ? maxH : -2));
        if (u.size() > 1) {
            TextView all = text(14, ACCENT);
            all.setTypeface(Typeface.DEFAULT_BOLD);
            all.setGravity(Gravity.CENTER);
            all.setPadding(dp(18), dp(10), dp(18), dp(10));
            all.setBackground(outline(ACCENT));
            all.setText("↺  Clear all " + u.size());
            all.setOnClickListener(v -> ask("Clear all " + u.size() + "?", "They'll start from the beginning. Shows you've finished stay marked as heard.", "Clear all",
                    () -> { for (Episode e : u) clearProgress(e); dlg.dismiss(); toast("Cleared " + u.size() + " shows back to the start"); rebuildRows(); }));
            LinearLayout.LayoutParams al = new LinearLayout.LayoutParams(-2, -2);
            al.gravity = Gravity.CENTER_HORIZONTAL;
            al.topMargin = dp(12);
            c.addView(all, al);
        }
        showSheet(dlg, c);
    }

    View unfinishedRow(android.app.Dialog dlg, Episode e) {
        final int at = savedPos(e);
        LinearLayout r = new LinearLayout(this);
        r.setGravity(Gravity.CENTER_VERTICAL);
        r.setPadding(dp(12), dp(8), dp(6), dp(8));
        r.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x22FFFFFF), null, round(Color.WHITE, dp(12))));
        ImageView iv = art(dp(8));
        images.show(iv, e.art, dp(48));
        r.addView(iv, new LinearLayout.LayoutParams(dp(48), dp(48)));
        LinearLayout t = column();
        t.setPadding(dp(14), 0, dp(8), 0);
        TextView title = text(15, FG);
        oneLine(title);
        title.setText(e.label());
        TextView left = text(12, DIM);
        ProgressBar pb = bar();
        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(-1, dp(3));
        pl.topMargin = dp(5);
        t.addView(title); t.addView(left); t.addView(pb, pl);
        r.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
        TextView b = text(17, FG);
        b.setGravity(Gravity.CENTER);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        r.addView(b, new LinearLayout.LayoutParams(dp(64), dp(40)));
        Runnable[] show = new Runnable[1];
        show[0] = () -> {
            boolean cleared = savedPos(e) == 0;
            int sec = at / 1000;
            left.setText(cleared ? "Back at the start" : e.dur > 0 ? Episode.clock(Math.max(0, e.dur - sec)) + " left  ·  stopped at " + Episode.clock(sec) : "Stopped at " + Episode.clock(sec));
            left.setTextColor(cleared ? PILL_FG : DIM);
            pb.setProgress(cleared || e.dur <= 0 ? 0 : sec * 1000 / e.dur);
            title.setTextColor(cleared ? DIM : FG);
            b.setText(cleared ? "Undo" : "↺");
            b.setTextSize(cleared ? 13 : 19);
            b.setTextColor(cleared ? PILL_FG : FG);
            b.setBackground(cleared ? null : outline(LINE));
            b.setContentDescription(cleared ? "Undo: put back your place in " + e.label() : "Clear " + e.label() + " back to the start");
        };
        b.setOnClickListener(v -> {
            if (savedPos(e) == 0) {   // Undo
                prefs().edit().putInt("pos_" + e.id, at).apply();
                PlayerService s = PlayerService.current;
                if (s != null && s.now() != null && s.now().id.equals(e.id)) s.seekTo(at);
            }
            else clearProgress(e);
            show[0].run();
            rebuildRows();
        });
        r.setOnClickListener(v -> { dlg.dismiss(); play(e, e.special ? specials : episodes); });
        show[0].run();
        return r;
    }

    /** The rounded panel every bottom sheet sits in, with its grab handle. */
    LinearLayout sheetBody() {
        LinearLayout c = column();
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xFF1A1D22);
        float r = dp(22);
        bg.setCornerRadii(new float[]{r, r, r, r, 0, 0, 0, 0});
        c.setBackground(bg);
        c.setPadding(dp(8), dp(10), dp(8), dp(28));
        View handle = new View(this);
        handle.setBackground(round(LINE, dp(2)));
        LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(dp(36), dp(4));
        hl.gravity = Gravity.CENTER_HORIZONTAL;
        hl.bottomMargin = dp(12);
        c.addView(handle, hl);
        return c;
    }

    void showSheet(android.app.Dialog dlg, LinearLayout c) {
        dlg.requestWindowFeature(android.view.Window.FEATURE_NO_TITLE);
        dlg.setContentView(c);
        android.view.Window w = dlg.getWindow();
        if (w != null) {
            w.setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));
            w.setLayout(-1, -2);
            w.setGravity(Gravity.BOTTOM);
            w.setWindowAnimations(android.R.style.Animation_InputMethod);   // slides up from the bottom
        }
        dlg.show();
    }

    void markHeard(Episode e, boolean heard) {
        android.content.SharedPreferences.Editor ed = prefs().edit();
        if (heard) ed.putBoolean("done_" + e.id, true).remove("pos_" + e.id);
        else ed.remove("done_" + e.id);
        ed.apply();
    }

    interface Do { void run(PlayerService s); }

    /** Run once the player service is up (it starts on the first play). */
    void svc(Do d) {
        if (PlayerService.current != null) { d.run(PlayerService.current); return; }
        startForegroundService(new Intent(this, PlayerService.class));
        ui.post(new Runnable() { int tries; public void run() {
            if (PlayerService.current != null) d.run(PlayerService.current);
            else if (tries++ < 100) ui.postDelayed(this, 30);
        }});
    }

    // ---- little helpers ----
    /** The list's touch highlight, without the grey band a remote's selection would leave behind the focused row. */
    static android.graphics.drawable.Drawable pressedOnly() {
        android.graphics.drawable.StateListDrawable d = new android.graphics.drawable.StateListDrawable();
        d.addState(new int[]{android.R.attr.state_pressed}, new android.graphics.drawable.ColorDrawable(0x22FFFFFF));
        return d;
    }

    int dp(float v) { return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()); }
    TextView text(float sp, int color) { TextView t = new TextView(this); t.setTextSize(sp); t.setTextColor(color); return t; }
    LinearLayout column() { LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); return l; }
    static void oneLine(TextView t) { t.setSingleLine(true); t.setEllipsize(TextUtils.TruncateAt.END); }
    static GradientDrawable round(int color, float r) { GradientDrawable g = new GradientDrawable(); g.setColor(color); g.setCornerRadius(r); return g; }
    GradientDrawable outline(int color) { GradientDrawable g = new GradientDrawable(); g.setColor(0); g.setStroke(dp(1.5f), color); g.setCornerRadius(dp(22)); return g; }
    ImageView art(int radius) {
        ImageView iv = new ImageView(this);
        iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
        iv.setBackground(round(CARD, radius));
        iv.setClipToOutline(true);
        return iv;
    }
    ProgressBar bar() {
        ProgressBar pb = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        pb.setMax(1000);
        pb.setProgressTintList(android.content.res.ColorStateList.valueOf(ACCENT));
        pb.setProgressBackgroundTintList(android.content.res.ColorStateList.valueOf(LINE));
        return pb;
    }
    void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_SHORT).show(); }
    void ask(String title, String msg, String yes, Runnable r) {
        Sheet.tell(this, title, msg, new String[]{"Cancel", yes}, new Runnable[]{null, r});
    }
    /** One line that shrinks (between min and max sp) instead of being cut off, for narrow screens and large text
     *  settings. Needs a fixed width and height from its layout. (setSingleLine would stop the shrinking.) */
    static TextView fit(TextView t, int min, int max) {
        t.setMaxLines(1);
        t.setAutoSizeTextTypeUniformWithConfiguration(min, max, 1, android.util.TypedValue.COMPLEX_UNIT_SP);
        return t;
    }

    TextView button(String s, float sp, View.OnClickListener l) {
        TextView b = text(sp, FG);
        b.setText(s);
        b.setGravity(Gravity.CENTER);
        b.setPadding(dp(8), dp(10), dp(8), dp(10));
        b.setOnClickListener(l);
        return b;
    }
}
