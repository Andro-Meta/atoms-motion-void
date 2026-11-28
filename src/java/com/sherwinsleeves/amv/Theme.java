package com.sherwinsleeves.amv;

import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.Drawable;

/** The redesign's surfaces, drawn from the art in assets/wiki/ui (make_ui_art.py): dark paper, parchment, the framed
 *  hero card with gold corners, and the torn-paper edge of the bottom bar. Bitmaps are loaded once. */
final class Theme {
    static Bitmap paper, parchment, torn;
    static Bitmap bmp(Context c, String name) {
        try (java.io.InputStream in = c.getAssets().open("wiki/ui/" + name + ".webp")) { return BitmapFactory.decodeStream(in); }
        catch (Exception e) { return null; }
    }
    static void load(Context c) {
        if (paper == null) paper = bmp(c, "paper-dark");
        if (parchment == null) parchment = bmp(c, "parchment");
        if (torn == null) torn = bmp(c, "torn-edge");
    }
    static float dp(Context c, float v) { return v * c.getResources().getDisplayMetrics().density; }

    /** A rounded surface filled with a repeating texture (falls back to a flat colour). */
    static class Surface extends Drawable {
        final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), rule = new Paint(Paint.ANTI_ALIAS_FLAG);
        final float r, inset; final Drawable corner; final RectF box = new RectF();
        Surface(Bitmap tile, int color, float r, Drawable corner, float inset, int ruleColor, float tileScale) {
            this.r = r; this.corner = corner; this.inset = inset;
            fill.setColor(color);
            if (tile != null) {
                BitmapShader s = new BitmapShader(tile, Shader.TileMode.REPEAT, Shader.TileMode.REPEAT);
                Matrix mx = new Matrix(); mx.setScale(tileScale, tileScale); s.setLocalMatrix(mx);
                fill.setShader(s);
            }
            rule.setStyle(Paint.Style.STROKE); rule.setColor(ruleColor); rule.setStrokeWidth(Math.max(1f, inset / 6f));
        }
        @Override public void draw(Canvas c) {
            box.set(getBounds());
            c.drawRoundRect(box, r, r, fill);
            if (inset > 0) {
                RectF in = new RectF(box.left + inset, box.top + inset, box.right - inset, box.bottom - inset);
                c.drawRoundRect(in, r * .6f, r * .6f, rule);
                if (corner != null) {   // the ornament in each corner, turned to face it
                    int s = (int) (inset * 4);
                    for (int k = 0; k < 4; k++) {
                        c.save();
                        float x = k == 1 || k == 2 ? box.right - inset / 2 : box.left + inset / 2, y = k >= 2 ? box.bottom - inset / 2 : box.top + inset / 2;
                        c.translate(x, y); c.rotate(90 * k);
                        corner.setBounds(0, 0, s, s); corner.draw(c);
                        c.restore();
                    }
                }
            }
        }
        @Override public void getOutline(Outline o) { o.setRoundRect(getBounds(), r); }   // for elevation shadows
        @Override public void setAlpha(int a) { fill.setAlpha(a); }
        @Override public void setColorFilter(ColorFilter f) { fill.setColorFilter(f); }
        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
    }

    /** Hero cards (Continue listening, Where was I?): dark paper, a thin gold rule, ornate gold corners. */
    static Drawable framed(Context c) {
        load(c);
        Drawable corner = c.getDrawable(R.drawable.gold_corner);
        return new Surface(paper, MainActivity.CARD, dp(c, 16), corner, dp(c, 6), 0x8CE8A33D, 1f);
    }
    /** Cream cards (postcards, the Chapter 30 card, Stalwart file): parchment. */
    static Drawable parchment(Context c, float radiusDp) {
        load(c);
        return new Surface(parchment, 0xFFE9DCC0, dp(c, radiusDp), null, 0, 0, .5f);
    }
    /** Plain dark paper, for sheets and story cards. */
    static Drawable paper(Context c, int color, float radiusDp) {
        load(c);
        return new Surface(paper, color, dp(c, radiusDp), null, 0, 0, 1f);
    }

    /** The bottom bar: a strip of aged paper whose top edge is torn; the torn band (tornH px) sits over the page. */
    static class TornBar extends Drawable {
        final Paint p = new Paint(Paint.FILTER_BITMAP_FLAG); final int color, tornH;
        TornBar(int color, int tornH) { this.color = color; this.tornH = tornH; }
        @Override public void draw(Canvas c) {
            Rect b = getBounds();
            if (b.height() > b.width() * 2) {   // a side rail: the torn edge runs down its right side
                p.setColor(color); c.drawRect(b.left, b.top, b.right - tornH, b.bottom, p);
                if (torn != null) {
                    c.save(); c.translate(b.right, b.top); c.rotate(90);
                    int w = Math.round(torn.getWidth() * (tornH * 2f / torn.getHeight()));
                    for (int x = 0; x < b.height(); x += w) c.drawBitmap(torn, null, new Rect(x, 0, x + w, tornH * 2), p);
                    c.restore();
                }
                return;
            }
            p.setColor(color); c.drawRect(b.left, b.top + tornH, b.right, b.bottom, p);
            if (torn != null) {   // the torn edge, repeated across at its own aspect
                int w = Math.round(torn.getWidth() * (tornH * 2f / torn.getHeight()));
                for (int x = b.left; x < b.right; x += w) c.drawBitmap(torn, null, new Rect(x, b.top, x + w, b.top + tornH * 2), p);
            }
        }
        @Override public void setAlpha(int a) {}
        @Override public void setColorFilter(ColorFilter f) {}
        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
    }
    static Drawable tornBar(Context c, int color) { load(c); return new TornBar(color, (int) dp(c, 10)); }
}
