package com.sherwinsleeves.amv;

import android.app.Activity;
import android.app.Dialog;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.content.res.ColorStateList;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** The app's one dialog style: a sheet that slides up from the bottom, with a serif title, plain words,
 *  option cards and pill buttons. Used for Sound, confirmations and updates, so nothing looks like stock Android. */
final class Sheet {
    final Activity a;
    final Dialog dlg;
    final LinearLayout body;    // scrolls when tall
    final LinearLayout foot;    // the buttons, always in view
    private final LinearLayout root;

    Sheet(Activity a, String title, String sub) {
        this.a = a;
        dlg = new Dialog(a);
        root = new LinearLayout(a);
        root.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xFF1E1A17);
        float r = dp(24);
        bg.setCornerRadii(new float[]{r, r, r, r, 0, 0, 0, 0});
        root.setBackground(bg);
        root.setPadding(dp(20), dp(10), dp(20), dp(20));
        View handle = new View(a);
        handle.setBackground(round(MainActivity.LINE, dp(2)));
        LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(dp(36), dp(4));
        hl.gravity = Gravity.CENTER_HORIZONTAL;
        hl.bottomMargin = dp(14);
        root.addView(handle, hl);
        TextView t = text(22, MainActivity.FG);
        t.setTypeface(Typeface.create(Typeface.SERIF, Typeface.BOLD));
        t.setText(title);
        root.addView(t);
        if (sub != null) {
            TextView s = text(14, MainActivity.DIM);
            s.setText(sub);
            s.setLineSpacing(0, 1.2f);
            s.setPadding(0, dp(6), 0, 0);
            root.addView(s);
        }
        ScrollView sc = new ScrollView(a);
        body = new LinearLayout(a);
        body.setOrientation(LinearLayout.VERTICAL);
        body.setPadding(0, dp(8), 0, dp(4));
        sc.addView(body);
        root.addView(sc, new LinearLayout.LayoutParams(-1, -2, 1f));
        foot = new LinearLayout(a);
        foot.setGravity(Gravity.CENTER_VERTICAL | Gravity.END);
        foot.setPadding(0, dp(14), 0, 0);
        root.addView(foot);
    }

    /** A paragraph of plain text. */
    Sheet say(String s) {
        TextView t = text(15, MainActivity.FG);
        t.setText(s);
        t.setLineSpacing(0, 1.3f);
        t.setPadding(0, dp(6), 0, dp(6));
        body.addView(t);
        return this;
    }

    /** A small caps label over a group. */
    Sheet label(String s) {
        TextView t = text(11, MainActivity.ACCENT);
        t.setText(s);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setLetterSpacing(0.12f);
        t.setPadding(dp(2), dp(16), 0, dp(8));
        body.addView(t);
        return this;
    }

    /** A tappable card: a title, a line saying what it does, and (when chosen) the accent ring and a tick. */
    TextView[] card(String title, String what, boolean chosen, View.OnClickListener click) {
        LinearLayout c = new LinearLayout(a);
        c.setGravity(Gravity.CENTER_VERTICAL);
        c.setPadding(dp(16), dp(12), dp(14), dp(12));
        LinearLayout tx = new LinearLayout(a);
        tx.setOrientation(LinearLayout.VERTICAL);
        TextView t = text(16, MainActivity.FG);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setText(title);
        tx.addView(t);
        if (what != null) {
            TextView w = text(13, MainActivity.DIM);
            w.setText(what);
            w.setLineSpacing(0, 1.15f);
            w.setPadding(0, dp(3), 0, 0);
            tx.addView(w);
        }
        tx.setPadding(0, 0, dp(12), 0);
        c.addView(tx, new LinearLayout.LayoutParams(0, -2, 1));
        TextView tick = text(16, Color.WHITE);
        tick.setGravity(Gravity.CENTER);
        c.addView(tick, new LinearLayout.LayoutParams(dp(28), dp(28)));
        TextView[] parts = {t, tick};
        c.setTag(parts);
        mark(c, chosen);
        c.setOnClickListener(click);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = dp(8);
        body.addView(c, lp);
        return parts;
    }

    /** Show a card as chosen or not. */
    void mark(View card, boolean chosen) {
        GradientDrawable g = round(chosen ? MainActivity.PILL : 0x14FFFFFF, dp(16));
        if (chosen) g.setStroke(dp(1.5f), MainActivity.ACCENT);
        card.setBackground(new RippleDrawable(ColorStateList.valueOf(0x22FFFFFF), g, null));
        TextView tick = ((TextView[]) card.getTag())[1];
        tick.setText(chosen ? "✓" : "");
        tick.setBackground(chosen ? round(MainActivity.ACCENT, dp(14)) : null);
    }

    /** A pill button in the footer. primary = filled accent; otherwise a quiet text button. */
    Sheet button(String label, boolean primary, Runnable run) {
        TextView b = text(15, primary ? Color.WHITE : MainActivity.FG);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setText(label);
        b.setGravity(Gravity.CENTER);
        b.setPadding(dp(18), 0, dp(18), 0);
        b.setMinWidth(dp(88));
        b.setBackground(new RippleDrawable(ColorStateList.valueOf(0x33FFFFFF), primary ? round(MainActivity.ACCENT, dp(22)) : round(0x00000000, dp(22)), round(Color.WHITE, dp(22))));
        b.setOnClickListener(v -> { dlg.dismiss(); if (run != null) run.run(); });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, dp(44));
        lp.leftMargin = dp(8);
        foot.addView(b, lp);
        return this;
    }

    /** A button pushed to the left edge (for a side action like "Test it" or "Skip this version"). */
    Sheet aside(String label, Runnable run) {
        TextView b = text(14, MainActivity.PILL_FG);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setText(label);
        b.setGravity(Gravity.CENTER_VERTICAL);
        b.setPadding(dp(4), 0, dp(12), 0);
        b.setOnClickListener(v -> { dlg.dismiss(); if (run != null) run.run(); });
        foot.addView(b, 0, new LinearLayout.LayoutParams(0, dp(44), 1));
        return this;
    }

    Dialog show() {
        dlg.requestWindowFeature(Window.FEATURE_NO_TITLE);
        dlg.setContentView(root);
        Window w = dlg.getWindow();
        if (w != null) {
            w.setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));
            w.setLayout(-1, -2);
            w.setGravity(Gravity.BOTTOM);
            w.setWindowAnimations(android.R.style.Animation_InputMethod);   // slides up from the bottom
        }
        root.setMinimumHeight(0);
        root.post(() -> {   // never taller than most of the screen; the body scrolls instead
            int max = (int) (a.getResources().getDisplayMetrics().heightPixels * 0.86);
            if (root.getHeight() > max) { root.getLayoutParams().height = max; root.requestLayout(); }
        });
        dlg.show();
        return dlg;
    }

    /** A plain question or notice: title, words, then the buttons (the last one is the main action). */
    static Dialog tell(Activity a, String title, String msg, String[] labels, Runnable[] runs) {
        Sheet s = new Sheet(a, title, null);
        if (msg != null && !msg.isEmpty()) s.say(msg);
        for (int i = 0; i < labels.length; i++) s.button(labels[i], i == labels.length - 1, runs[i]);
        return s.show();
    }

    int dp(float v) { return (int) (v * a.getResources().getDisplayMetrics().density + 0.5f); }
    TextView text(float sp, int color) { TextView t = new TextView(a); t.setTextSize(sp); t.setTextColor(color); return t; }
    static GradientDrawable round(int color, float r) { GradientDrawable g = new GradientDrawable(); g.setColor(color); g.setCornerRadius(r); return g; }
}
