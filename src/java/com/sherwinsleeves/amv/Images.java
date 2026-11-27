package com.sherwinsleeves.amv;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Handler;
import android.os.Looper;
import android.util.LruCache;
import android.widget.ImageView;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Episode art: memory cache, then a file cache, then the web (once). */
final class Images {
    final Context c;
    final Handler ui = new Handler(Looper.getMainLooper());
    final ExecutorService pool = Executors.newFixedThreadPool(4);
    final LruCache<String, Bitmap> mem = new LruCache<String, Bitmap>(24 * 1024 * 1024) {
        @Override protected int sizeOf(String k, Bitmap b) { return b.getByteCount(); }
    };

    Images(Context c) { this.c = c; }

    void show(final ImageView v, final String url, final int px) {
        v.setTag(url);
        if (url == null || url.isEmpty()) { v.setImageDrawable(null); return; }
        Bitmap b = mem.get(url + px);
        if (b != null) { v.setImageBitmap(b); return; }
        v.setImageDrawable(null);
        pool.execute(() -> {
            Bitmap got = load(url, px);
            if (got == null) return;
            mem.put(url + px, got);
            ui.post(() -> { if (url.equals(v.getTag())) v.setImageBitmap(got); });
        });
    }

    Bitmap load(String url, int px) {
        File f = new File(c.getCacheDir(), "img" + Integer.toHexString(url.hashCode()));
        try {
            if (!f.exists()) {
                HttpURLConnection h = (HttpURLConnection) new URL(url).openConnection();
                h.setConnectTimeout(10000); h.setReadTimeout(20000);
                h.setRequestProperty("User-Agent", "Mozilla/5.0");
                byte[] b = Episode.read(h.getInputStream());
                try (FileOutputStream o = new FileOutputStream(f)) { o.write(b); }
            }
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inJustDecodeBounds = true;
            BitmapFactory.decodeFile(f.getPath(), o);
            int s = 1;
            while (o.outWidth / (s * 2) >= px && o.outHeight / (s * 2) >= px) s *= 2;
            o = new BitmapFactory.Options();
            o.inSampleSize = s;
            return BitmapFactory.decodeStream(new FileInputStream(f), null, o);
        } catch (Exception e) { return null; }
    }
}
