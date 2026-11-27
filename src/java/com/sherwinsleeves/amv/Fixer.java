package com.sherwinsleeves.amv;

import android.content.Intent;
import android.graphics.Typeface;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.style.BackgroundColorSpan;
import android.text.style.ForegroundColorSpan;
import android.text.style.StyleSpan;
import android.text.style.UnderlineSpan;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/**
 * "Fill the gaps": walks through every spot in the scripts nobody could make out (assets/fixes.json), plays the
 * audio right there, shows what four transcriptions heard, and keeps what you type. Your words replace the "…"
 * in the script view (underlined), and Share sends them all as text so they can go into the master transcripts.
 */
class Fixer {
    static final char MARK = '⁣';   // invisible: wraps a word you filled in, so the script view can underline it

    static class Item {
        String key, ep, word, before, after, anchor, note, ctxBefore, ctxAfter, pb, pa, heardAs;   // pb/pa: whole sentences either side, for "fix the whole sentence"   // ctx*: what the reader sees, across paragraphs
        int line, para, k;
        double at = -1;   // where the gap really is in the audio (located by its neighbouring words), -1 if not found
        boolean all;
        List<String> heard = new ArrayList<>();
    }

    static List<Item> items;

    static List<Item> items(MainActivity a) {
        if (items != null) return items;
        items = new ArrayList<>();
        try {
            JSONArray arr = new JSONObject(new String(Episode.read(a.getAssets().open("fixes.json")), "UTF-8")).getJSONArray("items");
            for (int i = 0; i < arr.length(); i++) {
                JSONObject o = arr.getJSONObject(i);
                Item t = new Item();
                t.key = o.getString("key"); t.ep = o.getString("ep"); t.line = o.getInt("line"); t.para = o.getInt("para");
                t.at = o.optDouble("at", -1);
                t.k = o.optInt("k", -1); t.word = o.isNull("word") ? null : o.optString("word", null); t.all = o.optBoolean("all");
                t.before = o.optString("before"); t.after = o.optString("after");
                t.ctxBefore = o.optString("ctxBefore", t.before); t.ctxAfter = o.optString("ctxAfter", t.after);
                t.heardAs = o.optString("heardAs", null);
                t.pb = o.isNull("pb") ? null : o.optString("pb", null); t.pa = o.isNull("pa") ? null : o.optString("pa", null); t.anchor = o.optString("anchor"); t.note = o.optString("note", "");
                JSONArray h = o.optJSONArray("heard");
                if (h != null) for (int j = 0; j < h.length(); j++) t.heard.add(h.getString(j));
                items.add(t);
            }
        } catch (Exception ignored) {}
        return items;
    }

    /** Every answer so far, as JSON, in the app's own folder on shared storage (readable over USB/adb). */
    static void export(MainActivity a) {
        try {
            JSONArray arr = new JSONArray();
            for (Item t : items(a)) {
                String s = answer(a, t);
                if (s == null) continue;
                JSONObject o = new JSONObject().put("key", t.key).put("answer", s);
                String orig = a.prefs().getString("fixo_" + t.key, null);
                if (orig != null) o.put("orig", orig);
                arr.put(o);
            }
            java.io.File dir = a.getExternalFilesDir(null);
            if (dir == null) return;
            try (java.io.FileOutputStream o = new java.io.FileOutputStream(new java.io.File(dir, "fix_answers.json"))) { o.write(arr.toString(1).getBytes("UTF-8")); }
        } catch (Exception ignored) {}
    }

    static String answer(MainActivity a, Item t) { return a.prefs().getString("fix_" + t.key, null); }   // null: not done; "": can't tell
    static int open(MainActivity a, String ep) { int n = 0; for (Item t : items(a)) if ((ep == null || t.ep.equals(ep)) && answer(a, t) == null) n++; return n; }
    static int filled(MainActivity a) { int n = 0; for (Item t : items(a)) { String s = answer(a, t); if (s != null && !s.isEmpty()) n++; } return n; }

    /** Which paragraph, and where in it, an item sits: after its anchor text, else the paragraph nearest its time that starts there. */
    static int[] locate(Item t, List<Integer> at, List<String> text) {
        String target = t.word != null ? t.word : "…";
        int best = -1, bestPos = -1, bestD = Integer.MAX_VALUE;
        for (int i = 0; i < text.size(); i++) {
            String p = text.get(i);
            int from = 0;
            while (true) {
                int j = t.anchor.length() >= 4 ? p.indexOf(t.anchor, from) : (from == 0 && p.startsWith(t.anchor) ? 0 : -1);
                if (j < 0) break;
                int g = j + t.anchor.length();
                while (g < p.length() && p.charAt(g) == ' ') g++;
                if (p.startsWith(target, g)) {
                    int d = Math.abs(at.get(i) - t.para);
                    if (d < bestD) { best = i; bestPos = g; bestD = d; }
                }
                from = j + 1;
                if (t.anchor.length() < 4) break;
            }
        }
        return best < 0 ? null : new int[]{best, bestPos};
    }

    /** Put your answers into a script that was just loaded. */
    static final java.util.regex.Pattern END = java.util.regex.Pattern.compile("[.!?\u2026][\"\u201d\u2019']?(\\s|$)");
    /** The part of the sentence before the gap (from the last sentence end in `before`). */
    static String sentBefore(Item t) {
        java.util.regex.Matcher m = END.matcher(t.before); int start = 0;
        while (m.find()) if (m.end() < t.before.length()) start = m.end();
        return t.before.substring(start);
    }
    /** The rest of the sentence after the gap (up to the first sentence end in `after`). */
    static String sentAfter(Item t) {
        java.util.regex.Matcher m = END.matcher(t.after);
        return (m.find() ? t.after.substring(0, m.end()) : t.after).trim();
    }
    static String joinAfter(String after) { return after.isEmpty() || ",.?!;:\u2026".indexOf(after.charAt(0)) >= 0 ? after : " " + after; }
    /** The whole sentence with the gap filled (or still "…"), ready to edit. */
    static String sentence(Item t, String fill) {
        if (t.pb != null && t.pa != null)
            return ((t.pb.isEmpty() ? "" : t.pb + " ") + (fill.isEmpty() ? (t.word != null ? t.word : "\u2026") : fill) + joinAfter(t.pa)).trim();
        String sb = sentBefore(t);
        return ((sb.isEmpty() ? "" : sb + " ") + (fill.isEmpty() ? (t.word != null ? t.word : "\u2026") : fill) + joinAfter(sentAfter(t))).trim();
    }

    static void apply(MainActivity a, Episode e, List<Integer> at, List<String> text) {
        for (Item t : items(a)) {
            if (!t.ep.equals(e.id)) continue;
            String ans = answer(a, t);
            if (ans == null || ans.isEmpty()) continue;
            String rep = MARK + ans + MARK;
            if (t.word != null && t.all && !ans.startsWith("§")) {
                for (int i = 0; i < text.size(); i++) text.set(i, text.get(i).replace(t.word, rep));
                continue;
            }
            int[] w = locate(t, at, text);
            if (w == null) continue;
            String p = text.get(w[0]);
            String target = t.word != null ? t.word : "…";
            int ge = w[1] + target.length();
            if (ans.startsWith("§") && changeWords(a, t, ans.substring(1), text, w[0])) continue;
            if (ans.startsWith("§")) {   // older answers: the gap's own sentence
                String sb = sentBefore(t), sa = sentAfter(t);
                int s0 = sb.isEmpty() ? w[1] : p.lastIndexOf(sb, w[1]);
                int s1 = sa.isEmpty() ? ge : p.indexOf(sa, ge);
                if (s0 >= 0 && s1 >= 0 && s1 - ge <= 3) {
                    text.set(w[0], p.substring(0, s0) + MARK + ans.substring(1) + MARK + p.substring(sa.isEmpty() ? ge : s1 + sa.length()));
                    continue;
                }
                rep = MARK + ans.substring(1) + MARK;   // couldn't find the sentence edges: put it at the gap
            }
            text.set(w[0], p.substring(0, w[1]) + rep + p.substring(ge));
        }
    }

    /** Compare your version with what you were shown and put just the changed words into the script.
     *  Returns false if the changed stretch can't be found (then the gap alone gets your text). */
    static boolean changeWords(MainActivity a, Item t, String mine, List<String> text, int near) {
        String shown = a.prefs().getString("fixo_" + t.key, null);
        if (shown == null) shown = sentence(t, "");
        String[] o = shown.split(" "), n = mine.trim().split("\\s+");
        int p = 0;
        while (p < o.length && p < n.length && o[p].equals(n[p])) p++;
        int q = 0;
        while (q < o.length - p && q < n.length - p && o[o.length - 1 - q].equals(n[n.length - 1 - q])) q++;
        if (q == 0 && p < n.length) {   // whole sentences left off the end of your version: not edited, keep them
            int keep = o.length;
            for (int i = o.length - 1; i > p; i--) if (o[i - 1].matches(".*[.!?…][\"”’']?") && endsLike(o, i, n)) { keep = i; break; }
            if (keep < o.length) o = java.util.Arrays.copyOf(o, keep);
            while (q < o.length - p && q < n.length - p && o[o.length - 1 - q].equals(n[n.length - 1 - q])) q++;
        }
        StringBuilder om = new StringBuilder(), nm = new StringBuilder();
        for (int i = p; i < o.length - q; i++) om.append(i > p ? " " : "").append(o[i]);
        for (int i = p; i < n.length - q; i++) nm.append(i > p ? " " : "").append(n[i]);
        if (om.length() == 0) return false;   // only words added: fall back to the gap
        String find = om.toString(), put = nm.length() == 0 ? "" : MARK + nm.toString() + MARK;
        for (int d = 0; d < text.size(); d++) {   // nearest paragraph first
            for (int i : new int[]{near + d, near - d}) {
                if (i < 0 || i >= text.size()) continue;
                int j = text.get(i).indexOf(find);
                if (j >= 0) { text.set(i, text.get(i).substring(0, j) + put + text.get(i).substring(j + find.length())); return true; }
            }
        }
        return false;
    }

    /** Does your version end the way the shown text does at word i (its last word, give or take punctuation)? */
    static boolean endsLike(String[] o, int i, String[] n) {
        String x = o[i - 1].replaceAll("[^A-Za-z0-9']", ""), y = n[n.length - 1].replaceAll("[^A-Za-z0-9']", "");
        return !x.isEmpty() && x.equalsIgnoreCase(y);
    }

    /** Script text with your words underlined in the accent colour. */
    static CharSequence styled(String s) {
        if (s.indexOf(MARK) < 0) return s;
        SpannableStringBuilder b = new SpannableStringBuilder();
        boolean in = false; int start = 0;
        for (char c : s.toCharArray()) {
            if (c == MARK) {
                if (in) { b.setSpan(new UnderlineSpan(), start, b.length(), 0); b.setSpan(new ForegroundColorSpan(MainActivity.ACCENT), start, b.length(), 0); }
                in = !in; start = b.length(); continue;
            }
            b.append(c);
        }
        return b;
    }

    // ---- the screen ----
    final MainActivity a;
    final FrameLayout view;
    final TextView where, count, context, note, listen;
    TextView modeBtn, askLabel;
    boolean sentenceMode;
    final EditText input;
    final LinearLayout chips;
    List<Item> list = new ArrayList<>();
    int at;
    String onlyEp;
    Runnable stopper;

    Fixer(MainActivity a) {
        this.a = a;
        view = new FrameLayout(a);
        view.setBackgroundColor(MainActivity.BG);
        view.setClickable(true);
        LinearLayout c = a.column();
        view.addView(c, new FrameLayout.LayoutParams(-1, -1));

        LinearLayout bar = new LinearLayout(a);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(a.dp(16), a.dp(8), a.dp(12), a.dp(4));
        TextView down = a.button("⌄", 36, v -> close());
        down.setPadding(0, 0, 0, 0);
        down.setContentDescription("Close");
        bar.addView(down, new LinearLayout.LayoutParams(a.dp(48), -2));
        LinearLayout tt = a.column();
        TextView lab = a.text(11, MainActivity.DIM);
        lab.setText("FILL THE GAPS");
        lab.setLetterSpacing(0.18f);
        lab.setTypeface(Typeface.DEFAULT_BOLD);
        count = a.text(15, MainActivity.FG);
        count.setTypeface(Typeface.create(Typeface.SERIF, Typeface.BOLD));
        tt.addView(lab); tt.addView(count);
        bar.addView(tt, new LinearLayout.LayoutParams(0, -2, 1));
        TextView share = a.text(14, MainActivity.ACCENT);
        share.setText("Share");
        share.setTypeface(Typeface.DEFAULT_BOLD);
        share.setPadding(a.dp(12), a.dp(10), a.dp(4), a.dp(10));
        share.setContentDescription("Share everything you've filled in");
        share.setOnClickListener(v -> share());
        bar.addView(share);
        c.addView(bar);

        ScrollView sc = new ScrollView(a);
        LinearLayout body = a.column();
        body.setPadding(a.dp(20), a.dp(8), a.dp(20), a.dp(32));
        sc.addView(body);
        c.addView(sc, new LinearLayout.LayoutParams(-1, 0, 1));

        where = a.text(12, MainActivity.ACCENT);
        where.setTypeface(Typeface.DEFAULT_BOLD);
        where.setLetterSpacing(0.08f);
        body.addView(where);

        context = a.text(18, 0xFF8A8079);
        context.setTypeface(Typeface.SERIF);
        context.setLineSpacing(0, 1.35f);
        context.setPadding(a.dp(18), a.dp(16), a.dp(18), a.dp(16));
        context.setBackground(MainActivity.round(MainActivity.CARD, a.dp(16)));
        LinearLayout.LayoutParams cl = new LinearLayout.LayoutParams(-1, -2);
        cl.topMargin = a.dp(10);
        body.addView(context, cl);

        modeBtn = a.text(14, MainActivity.ACCENT);
        modeBtn.setTypeface(Typeface.DEFAULT_BOLD);
        modeBtn.setPadding(a.dp(4), a.dp(12), a.dp(4), a.dp(2));
        modeBtn.setOnClickListener(v -> setMode(!sentenceMode, null));
        body.addView(modeBtn);

        note = a.text(13, MainActivity.DIM);
        note.setPadding(a.dp(4), a.dp(8), a.dp(4), 0);
        body.addView(note);

        LinearLayout play = new LinearLayout(a);
        play.setPadding(0, a.dp(14), 0, 0);
        listen = pill("▶  Listen here", true, v -> listen());
        play.addView(listen, new LinearLayout.LayoutParams(0, -2, 1));
        View gap = new View(a);
        play.addView(gap, new LinearLayout.LayoutParams(a.dp(10), 1));
        play.addView(pill("−5 s", false, v -> a.svc(s -> s.seekBy(-5))), new LinearLayout.LayoutParams(a.dp(72), -2));
        View gap2 = new View(a);
        play.addView(gap2, new LinearLayout.LayoutParams(a.dp(8), 1));
        play.addView(pill("+5 s", false, v -> a.svc(s -> s.seekBy(5))), new LinearLayout.LayoutParams(a.dp(72), -2));
        body.addView(play);

        TextView ql = askLabel = section("WHAT DO YOU HEAR?");
        body.addView(ql);
        LinearLayout in = new LinearLayout(a);
        in.setGravity(Gravity.CENTER_VERTICAL);
        input = new EditText(a);
        input.setTextColor(MainActivity.FG);
        input.setHintTextColor(0xFF6E655F);
        input.setHint("Type the missing words");
        input.setTextSize(17);
        input.setSingleLine(true);
        input.setImeOptions(EditorInfo.IME_ACTION_DONE);
        input.setBackground(MainActivity.round(MainActivity.CARD, a.dp(12)));
        input.setPadding(a.dp(14), a.dp(12), a.dp(14), a.dp(12));
        input.setOnEditorActionListener((v, id, ev) -> { if (sentenceMode) return false; save(); return true; });
        input.addTextChangedListener(new android.text.TextWatcher() {
            public void beforeTextChanged(CharSequence s, int i, int j, int k) {}
            public void onTextChanged(CharSequence s, int i, int j, int k) { drawContext(s.toString()); }
            public void afterTextChanged(android.text.Editable s) {}
        });
        in.addView(input, new LinearLayout.LayoutParams(0, -2, 1));
        View g2 = new View(a);
        in.addView(g2, new LinearLayout.LayoutParams(a.dp(10), 1));
        TextView ok = pill("Save", true, v -> save());
        in.addView(ok, new LinearLayout.LayoutParams(a.dp(88), -2));
        body.addView(in);

        body.addView(section("THE TRANSCRIPTIONS HEARD"));
        HorizontalScrollView hs = new HorizontalScrollView(a);
        hs.setHorizontalScrollBarEnabled(false);
        chips = new LinearLayout(a);
        hs.addView(chips);
        body.addView(hs);

        LinearLayout nav = new LinearLayout(a);
        nav.setPadding(0, a.dp(24), 0, 0);
        nav.addView(pill("‹  Back", false, v -> go(at - 1)), new LinearLayout.LayoutParams(0, -2, 1));
        View g3 = new View(a); nav.addView(g3, new LinearLayout.LayoutParams(a.dp(10), 1));
        nav.addView(pill("Can't tell", false, v -> { a.prefs().edit().putString("fix_" + list.get(at).key, "").commit(); export(a); next(); }), new LinearLayout.LayoutParams(0, -2, 1));
        View g4 = new View(a); nav.addView(g4, new LinearLayout.LayoutParams(a.dp(10), 1));
        nav.addView(pill("Skip  ›", false, v -> go(at + 1)), new LinearLayout.LayoutParams(0, -2, 1));
        body.addView(nav);

        TextView how = a.text(12, 0xFF6E655F);
        how.setText("These are the spots where nobody could make out the words. Four separate transcriptions (two speech models, with and without the music) are shown when they heard something. Your answer replaces the “…” in the script, underlined. Share sends everything you've filled in.");
        how.setLineSpacing(0, 1.25f);
        how.setPadding(0, a.dp(24), 0, 0);
        body.addView(how);

        export(a);   // answers saved before this version get written out too
        view.setVisibility(View.GONE);
        view.setElevation(a.dp(18));
        a.root.addView(view, new FrameLayout.LayoutParams(-1, -1));
    }

    TextView pill(String s, boolean primary, View.OnClickListener l) {
        TextView b = a.button(s, 15, l);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setTextColor(primary ? MainActivity.BG : MainActivity.FG);
        b.setBackground(primary ? MainActivity.round(MainActivity.ACCENT, a.dp(22)) : a.outline(MainActivity.LINE));
        return b;
    }

    TextView section(String s) {
        TextView t = a.text(11, MainActivity.DIM);
        t.setText(s);
        t.setLetterSpacing(0.18f);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(a.dp(4), a.dp(22), 0, a.dp(8));
        return t;
    }

    /** Open on the first open spot (in one episode, or anywhere). */
    void show(String ep) {
        onlyEp = ep;
        list.clear();
        for (Item t : items(a)) if (ep == null || t.ep.equals(ep)) list.add(t);
        if (list.isEmpty()) { Toast.makeText(a, "No gaps left here.", Toast.LENGTH_SHORT).show(); return; }
        int first = 0;
        for (int i = 0; i < list.size(); i++) if (answer(a, list.get(i)) == null) { first = i; break; }
        view.setVisibility(View.VISIBLE);
        go(first);
    }

    boolean visible() { return view.getVisibility() == View.VISIBLE; }

    void close() { hideKeys(); view.setVisibility(View.GONE); a.scriptFor = null; a.refresh(); }

    void go(int i) {
        if (list.isEmpty()) return;
        at = (i + list.size()) % list.size();
        Item t = list.get(at);
        Episode e = episode(t.ep);
        where.setText((e == null ? t.ep : e.label()).toUpperCase() + "   ·   " + Episode.clock((int) (t.at >= 0 ? t.at : t.line)));
        listen.setText(t.at >= 0 ? "▶  Listen here" : "▶  Listen near here");   // no checked position: the script's time, roughly
        String ans = answer(a, t);
        boolean whole = ans != null && ans.startsWith("§");
        setMode(whole, whole ? ans.substring(1) : ans == null ? "" : ans);
        if (!sentenceMode) {
        note.setText(t.word != null ? "Is “" + t.word + "” right? " + t.note : ans != null && ans.isEmpty() ? "Marked “can't tell”."
            : t.heardAs != null ? "Heard as one passage: “…" + t.heardAs + "…”" : "");
        note.setVisibility(note.getText().length() == 0 ? View.GONE : View.VISIBLE);
        }
        chips.removeAllViews();
        List<String> h = new ArrayList<>(t.heard);
        if (t.word != null && !h.contains(t.word)) h.add(0, t.word);
        if (h.isEmpty()) {
            TextView none = a.text(14, 0xFF6E655F);
            none.setMaxWidth(a.getResources().getDisplayMetrics().widthPixels - a.dp(48));   // wrap inside the scroller
            none.setText("The transcriptions didn't catch anything here. Your ears are the only hope.");
            chips.addView(none);
        }
        for (String s : h) {
            TextView ch = a.button(s, 15, v -> {
                if (!sentenceMode) { input.setText(s); input.setSelection(s.length()); return; }
                String cur = input.getText().toString(); int gi = cur.indexOf("…");
                if (gi >= 0) { input.setText(cur.substring(0, gi) + s + cur.substring(gi + 1)); input.setSelection(gi + s.length()); }
            });
            ch.setTextColor(MainActivity.FG);
            ch.setBackground(a.outline(MainActivity.ACCENT));
            ch.setPadding(a.dp(16), a.dp(9), a.dp(16), a.dp(9));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.rightMargin = a.dp(8);
            chips.addView(ch, lp);
        }
        int left = 0, done = 0;
        for (Item x : list) { String s = answer(a, x); if (s == null) left++; else if (!s.isEmpty()) done++; }
        count.setText((at + 1) + " of " + list.size() + (onlyEp == null ? "" : " in this show") + "  ·  " + done + " filled, " + left + " to go");
    }

    /** The last ~n characters of s, starting at a word. */
    static String tail(String s, int n) {
        if (s.length() <= n) return s;
        int i = s.indexOf(' ', s.length() - n);
        return "…" + (i < 0 ? s.substring(s.length() - n) : s.substring(i + 1));
    }

    /** Just the missing words, or the whole sentence around them (for when the words near the gap are off too). */
    void setMode(boolean whole, String value) {
        Item t = list.get(at);
        String cur = input.getText().toString().trim();
        if (value == null) value = whole ? sentence(t, sentenceMode ? "" : cur) : "";
        sentenceMode = whole;
        input.setSingleLine(!whole);
        if (whole) { input.setMaxLines(14); input.setHint("Correct the sentences as you hear them"); }
        else input.setHint("Type the missing words");
        if (whole) { note.setText("Change or delete any word he doesn't say. Sentences you leave off the end stay as they are."); note.setVisibility(View.VISIBLE); }
        else if (t.word == null) note.setVisibility(View.GONE);
        askLabel.setText(whole ? "THE SENTENCES AROUND THE GAP \u2014 CHANGE ANY WORD" : "WHAT DO YOU HEAR?");
        modeBtn.setText(whole ? "\u2039  Just fill the gap" : "\u270e  Words around it wrong? Fix the whole sentence");
        input.setText(value);
        input.setSelection(input.getText().length());
        drawContext(value);
    }

    /** The words around the gap, the gap itself lit up: your answer if you've typed one, else "  ?  ". */
    void drawContext(String typed) {
        Item t = list.get(at);
        if (sentenceMode) {   // your version of the sentence, set in place among the words around it
            SpannableStringBuilder b = new SpannableStringBuilder();
            String cb = t.ctxBefore.replace("\n\n", " "), ca = t.ctxAfter.replace("\n\n", " ");
            String sb = t.pb != null ? t.pb : sentBefore(t), sa = t.pa != null ? t.pa : sentAfter(t);
            int bi = sb.isEmpty() ? cb.length() : cb.lastIndexOf(sb);
            String pre = bi < 0 ? "" : cb.substring(0, bi);
            int ai = ca.indexOf(sa);
            String post = ai < 0 ? "" : ca.substring(ai + sa.length());
            b.append(tail(pre, 120));
            int s = b.length();
            b.append(typed.trim());
            b.setSpan(new ForegroundColorSpan(MainActivity.FG), s, b.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            b.setSpan(new UnderlineSpan(), s, b.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            b.append(post.length() > 100 ? post.substring(0, 100) + "…" : post);
            context.setText(b);
            return;
        }
        SpannableStringBuilder b = new SpannableStringBuilder();
        b.append(t.ctxBefore);
        b.append(' ');
        int s = b.length();
        String fill = typed.trim().isEmpty() ? (t.word != null ? t.word : "  ?  ") : typed.trim();
        b.append(fill);
        b.setSpan(new BackgroundColorSpan(MainActivity.ACCENT), s, b.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        b.setSpan(new ForegroundColorSpan(MainActivity.BG), s, b.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        b.setSpan(new StyleSpan(Typeface.BOLD), s, b.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        String after = t.ctxAfter;
        b.append(after.startsWith(",") || after.startsWith(".") || after.startsWith("?") || after.startsWith("!") ? "" : " ").append(after);
        int f = Math.max(0, s - 60);   // the words right next to the gap a little brighter, from a word start
        while (f > 0 && b.charAt(f - 1) != ' ') f--;
        b.setSpan(new ForegroundColorSpan(MainActivity.FG), f, s, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        context.setText(b);
    }

    void save() {
        String s = input.getText().toString().trim();
        if (s.isEmpty()) { Toast.makeText(a, "Type what you hear, or tap “Can't tell”.", Toast.LENGTH_SHORT).show(); return; }
        a.prefs().edit().putString("fix_" + list.get(at).key, (sentenceMode ? "§" : "") + s)
            .putString("fixo_" + list.get(at).key, sentenceMode ? sentence(list.get(at), "") : null).commit();
        export(a);
        a.scriptFor = null;   // the script picks it up next time it opens
        next();
    }

    void next() {
        hideKeys();
        for (int i = 1; i <= list.size(); i++) {
            int j = (at + i) % list.size();
            if (answer(a, list.get(j)) == null) { go(j); return; }
        }
        go(at + 1);
        Toast.makeText(a, "That's every gap here. Thank you! Tap Share to send them.", Toast.LENGTH_LONG).show();
    }

    void hideKeys() { ((InputMethodManager) a.getSystemService(android.content.Context.INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(input.getWindowToken(), 0); }

    Episode episode(String id) { for (Episode e : a.all) if (e.id.equals(id)) return e; return null; }

    /** Play about 15 seconds starting just before the spot, then pause. */
    void listen() {
        Item t = list.get(at);
        Episode e = episode(t.ep);
        if (e == null) return;
        int ms = (int) (Math.max(0, (t.at >= 0 ? t.at : t.line) - 8) * 1000);   // the whole highlighted sentence before the gap
        PlayerService cur = PlayerService.current;
        if (cur != null && cur.now() != null && cur.now().id.equals(e.id) && cur.dur() > 0) { cur.seekTo(ms); if (!cur.playing()) cur.toggle(); }
        else {
            a.prefs().edit().putInt("pos_" + e.id, ms).commit();
            List<Episode> one = new ArrayList<>(); one.add(e);
            a.svc(s -> s.play(one, 0));
        }
        // Pause 16 s after playback has REACHED the spot, not 16 s after the tap: a streamed episode can take most of
        // that just to buffer, which used to stop it before the gap.
        if (stopper != null) a.ui.removeCallbacks(stopper);
        final long t0 = android.os.SystemClock.uptimeMillis();
        listen.setText("⏳  Loading…");
        stopper = new Runnable() {
            long until = -1;
            public void run() {
                PlayerService s = PlayerService.current;
                long now = android.os.SystemClock.uptimeMillis();
                if (s == null || s.now() == null || !s.now().id.equals(e.id)) { listen.setText("▶  Listen here"); return; }
                if (until < 0) {
                    if (s.playing() && s.pos() >= ms - 1500) { until = now + 20000; listen.setText("▶  Listen here"); }
                    else if (now - t0 > 90000) { listen.setText("▶  Listen here"); return; }   // never got there: give up quietly
                } else if (now >= until) { if (s.playing()) s.toggle(); return; }
                a.ui.postDelayed(this, 250);
            }
        };
        a.ui.postDelayed(stopper, 250);
    }

    void share() {
        StringBuilder b = new StringBuilder("AMV script gaps filled in the app\n\n");
        int n = 0;
        for (Item t : items(a)) {
            String s = answer(a, t);
            if (s == null) continue;
            Episode e = episode(t.ep);
            String tail = t.before.length() > 50 ? t.before.substring(t.before.length() - 50) : t.before;
            String head = t.after.length() > 40 ? t.after.substring(0, 40) : t.after;
            b.append(e == null ? t.ep : e.label()).append(" ").append(Episode.clock(t.line)).append("  [").append(t.key).append("]\n")
             .append(s.startsWith("§") ? "WHOLE SENTENCE: " + s.substring(1) + "\n  (was: " + sentence(t, "") + ")\n\n"
                     : "…" + tail + " [" + (s.isEmpty() ? "can't tell" : s) + "] " + head + "…\n\n");
            n++;
        }
        if (n == 0) { Toast.makeText(a, "Nothing filled in yet.", Toast.LENGTH_SHORT).show(); return; }
        Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_SUBJECT, "AMV script gaps").putExtra(Intent.EXTRA_TEXT, b.toString());
        a.startActivity(Intent.createChooser(i, "Share your answers"));
    }
}
