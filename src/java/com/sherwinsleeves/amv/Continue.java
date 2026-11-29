package com.sherwinsleeves.amv;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import java.util.ArrayList;
import java.util.List;

/**
 * "Continue listening" for a TV home screen (Skyline Home's row): content://com.sherwinsleeves.amv.continue
 * Rows, newest first: the show left halfway last, the other unfinished ones, else the first one not heard.
 * Columns: episode (id, e.g. amv:22), title, subtitle ("17:23 left"), art (URL), progress (0-1000).
 * To play one: start MainActivity with the extra "play" = the episode id. Read-only; no listening history beyond this.
 */
public final class Continue extends ContentProvider {
    @Override public boolean onCreate() { return true; }

    @Override public Cursor query(Uri uri, String[] proj, String sel, String[] args, String sort) {
        MatrixCursor c = new MatrixCursor(new String[]{"_id", "episode", "title", "subtitle", "art", "progress"});
        SharedPreferences p = getContext().getSharedPreferences("amv", 0);
        List<Episode> all = Episode.load(getContext()), u = new ArrayList<>();
        String last = p.getString("last", "");
        for (Episode e : all) if (!p.getBoolean("done_" + e.id, false) && p.getInt("pos_" + e.id, 0) > 0) { if (e.id.equals(last)) u.add(0, e); else u.add(e); }
        if (u.isEmpty()) for (Episode e : all) if (!e.special && !p.getBoolean("done_" + e.id, false)) { u.add(e); break; }
        int n = 0;
        for (Episode e : u) {
            int at = p.getInt("pos_" + e.id, 0) / 1000;
            c.addRow(new Object[]{n++, e.id, e.label(), at > 0 && e.dur > 0 ? Episode.clock(Math.max(0, e.dur - at)) + " left" : at > 0 ? "Started" : "Up next",
                    e.art, e.dur > 0 ? Math.min(1000, at * 1000 / e.dur) : 0});
        }
        return c;
    }

    @Override public String getType(Uri uri) { return "vnd.android.cursor.dir/vnd.amv.continue"; }
    @Override public Uri insert(Uri uri, ContentValues v) { return null; }
    @Override public int delete(Uri uri, String s, String[] a) { return 0; }
    @Override public int update(Uri uri, ContentValues v, String s, String[] a) { return 0; }
}
