package com.sherwinsleeves.amv;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.IBinder;

import java.io.File;
import java.io.InputStream;
import java.io.RandomAccessFile;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Offline copies, fetched one at a time by this foreground service (so they carry on after the app is closed).
 * Each show goes to <app external files>/audio/<id>.mp3.part, resuming with Range after a dropped connection, and becomes
 * <id>.mp3 only when complete - so an .mp3 is always a whole show. The queue lives in "dl" prefs (id -> queue order), so
 * it survives the app being killed and carries on next time the app opens.
 */
public final class Downloads extends Service {
    static final int NONE = -1, DONE = 101;   // otherwise 0..99 = percent while queued / downloading
    static final Map<String, Integer> pct = new ConcurrentHashMap<>();
    static volatile Downloads running;
    static volatile List<Episode> known = new ArrayList<>();   // the activity's list, to look queued ids up

    static File dir(Context c) { File d = c.getExternalFilesDir("audio"); if (d != null) d.mkdirs(); return d; }
    static String name(Episode e) { return e.id.replaceAll("[^A-Za-z0-9]", "_") + ".mp3"; }
    static File file(Context c, Episode e) { File d = dir(c); return d == null ? null : new File(d, name(e)); }
    static File part(Context c, Episode e) { File d = dir(c); return d == null ? null : new File(d, name(e) + ".part"); }
    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("dl", Context.MODE_PRIVATE); }

    /** The finished local file, or null (so the player falls back to streaming). */
    static File local(Context c, Episode e) {
        File f = file(c, e);
        return f != null && f.length() > 0 ? f : null;
    }

    static int state(Context c, Episode e) {
        if (local(c, e) != null) return DONE;
        if (!prefs(c).contains(e.id)) return NONE;
        Integer p = pct.get(e.id);
        return p == null ? 0 : p;
    }

    static boolean busy(Context c) { return !prefs(c).getAll().isEmpty(); }

    static void start(Context c, Episode e) { startAll(c, java.util.Collections.singletonList(e)); }

    static void startAll(Context c, List<Episode> eps) {
        SharedPreferences.Editor ed = prefs(c).edit();
        long t = System.currentTimeMillis();
        for (Episode e : eps) if (local(c, e) == null && !prefs(c).contains(e.id)) ed.putLong(e.id, t++);
        ed.commit();
        resume(c);
    }

    /** Make sure the worker runs while anything is queued. */
    static void resume(Context c) {
        synchronized (Downloads.class) { if (busy(c) && running == null) c.startForegroundService(new Intent(c, Downloads.class)); }
    }

    static void delete(Context c, Episode e) {
        prefs(c).edit().remove(e.id).commit();   // the worker sees this and drops that one
        pct.remove(e.id);
        File f = file(c, e), pt = part(c, e);
        if (f != null) f.delete();
        if (pt != null) pt.delete();
    }

    /** Bytes used by downloads (finished and partial). */
    static long used(Context c) {
        long n = 0;
        File d = dir(c);
        File[] fs = d == null ? null : d.listFiles();
        if (fs != null) for (File f : fs) n += f.length();
        return n;
    }

    static String size(long b) {
        if (b < 1024 * 1024) return (b / 1024) + " KB";
        if (b < 1024L * 1024 * 1024) return (b / (1024 * 1024)) + " MB";
        return String.format(java.util.Locale.US, "%.1f GB", b / (1024.0 * 1024 * 1024));
    }

    // ---- the worker ----
    volatile String nowTitle = "";

    @Override public IBinder onBind(Intent i) { return null; }

    Thread worker;
    int lastStart;

    @Override public int onStartCommand(Intent i, int flags, int id) {
        lastStart = id;
        notifyProgress(0, 0);
        synchronized (Downloads.class) {
            running = this;
            if (worker == null || !worker.isAlive()) { worker = new Thread(this::work, "downloads"); worker.start(); }
        }
        return START_NOT_STICKY;
    }

    @Override public void onDestroy() { if (running == this) running = null; super.onDestroy(); }

    Episode nextQueued() {
        Map<String, ?> q = prefs(this).getAll();
        if (known.isEmpty()) known = Episode.load(this);
        Episode best = null;
        long at = Long.MAX_VALUE;
        for (Episode e : known) {
            Object v = q.get(e.id);
            if (v instanceof Long && (Long) v < at) { at = (Long) v; best = e; }
        }
        if (best == null && !q.isEmpty()) prefs(this).edit().clear().commit();   // ids no longer in the list
        return best;
    }

    void work() {
        while (true) {
            Episode e;
            synchronized (Downloads.class) {
                if ((e = nextQueued()) == null) { running = null; break; }
            }
            nowTitle = e.label();
            int fails = 0;
            while (prefs(this).contains(e.id) && local(this, e) == null) {
                try {
                    if (fetch(e)) fails = 0;
                } catch (Exception x) {
                    android.util.Log.w("amv", "download " + e.id + " (try " + (fails + 1) + "): " + x);
                    if (++fails > 12) {   // ~4 minutes without getting anywhere
                        prefs(this).edit().remove(e.id).commit(); pct.remove(e.id);
                        toast("Couldn't download " + e.label() + " - check the connection and try again.");
                        break;
                    }
                    try { Thread.sleep(Math.min(30000, 1000L << fails)); } catch (InterruptedException ignored) {}   // then resume where it stopped
                }
            }
        }
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf(lastStart);   // unless another start came in meanwhile
    }

    /** One connection's worth: append to the .part from where it stopped. Throws if the connection drops. */
    boolean fetch(Episode e) throws Exception {
        File pt = part(this, e);
        long have = pt.length();
        HttpURLConnection h = open(e.audio, have);
        int code = h.getResponseCode();
        if (code == 416 && have > 0) { h.disconnect(); finish(e, pt); return true; }   // already had all of it
        if (code != 200 && code != 206) { h.disconnect(); throw new java.io.IOException("HTTP " + code); }
        if (code == 200) have = 0;   // no Range support: start over
        long len = h.getContentLengthLong(), total = len < 0 ? -1 : have + len;
        byte[] buf = new byte[64 * 1024];
        long shown = 0;
        try (InputStream in = h.getInputStream(); RandomAccessFile out = new RandomAccessFile(pt, "rw")) {
            out.setLength(have);
            out.seek(have);
            int n;
            while ((n = in.read(buf)) > 0) {
                if (!prefs(this).contains(e.id)) { pt.delete(); return false; }   // stopped / deleted meanwhile
                out.write(buf, 0, n);
                have += n;
                long now = System.currentTimeMillis();
                if (now - shown > 700) {
                    shown = now;
                    int p = total > 0 ? (int) Math.min(99, have * 100 / total) : 0;
                    pct.put(e.id, p);
                    notifyProgress(p, have);
                }
            }
        } finally { h.disconnect(); }
        if (total > 0 && have < total) throw new java.io.IOException("connection ended at " + have + " of " + total);
        finish(e, pt);
        return true;
    }

    void finish(Episode e, File pt) {
        if (!prefs(this).contains(e.id)) { pt.delete(); return; }
        pt.renameTo(file(this, e));
        prefs(this).edit().remove(e.id).commit();
        pct.remove(e.id);
    }

    /** GET with Range, following redirects by hand (HttpURLConnection won't cross http <-> https). */
    static HttpURLConnection open(String url, long from) throws Exception {
        for (int i = 0; i < 8; i++) {
            HttpURLConnection h = (HttpURLConnection) new URL(url).openConnection();
            h.setInstanceFollowRedirects(false);
            h.setConnectTimeout(15000);
            h.setReadTimeout(30000);
            h.setRequestProperty("User-Agent", "Mozilla/5.0");
            if (from > 0) h.setRequestProperty("Range", "bytes=" + from + "-");
            int c = h.getResponseCode();
            String to = h.getHeaderField("Location");
            if (c >= 300 && c < 400 && to != null) { url = new URL(new URL(url), to).toString(); h.disconnect(); continue; }
            return h;
        }
        throw new java.io.IOException("too many redirects");
    }

    void toast(String s) { new android.os.Handler(android.os.Looper.getMainLooper()).post(() -> android.widget.Toast.makeText(this, s, android.widget.Toast.LENGTH_LONG).show()); }

    void notifyProgress(int p, long bytes) {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        nm.createNotificationChannel(new NotificationChannel("dl", "Downloads", NotificationManager.IMPORTANCE_LOW));
        int left = prefs(this).getAll().size();
        Notification n = new Notification.Builder(this, "dl")
                .setSmallIcon(android.R.drawable.stat_sys_download)
                .setContentTitle(nowTitle.isEmpty() ? "Downloading for offline listening" : nowTitle)
                .setContentText((left > 1 ? left + " shows left  ·  " : "") + (bytes > 0 ? size(bytes) : "starting…"))
                .setProgress(100, p, bytes == 0)
                .setOnlyAlertOnce(true).setOngoing(true)
                .setContentIntent(PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE))
                .build();
        if (android.os.Build.VERSION.SDK_INT >= 29) startForeground(2, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
        else startForeground(2, n);
    }
}
