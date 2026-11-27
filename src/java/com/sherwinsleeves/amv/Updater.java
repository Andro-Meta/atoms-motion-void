package com.sherwinsleeves.amv;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.PendingIntent;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInstaller;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Updates from GitHub. On launch (at most every 20 hours, unless turned off) it reads the repository's latest release;
 * a release carries the APK as an asset named AtomsMotionVoid-&lt;versionCode&gt;.apk. When that number is higher than
 * this app's, it offers the update with the release notes. "Update" downloads the APK and hands it to Android's own
 * installer (PackageInstaller), which asks the user to confirm. Android only accepts it if it's signed with the same key.
 */
final class Updater {
    static final String REPO = "Andro-Meta/atoms-motion-void";
    static final String API = "https://api.github.com/repos/" + REPO + "/releases/latest";
    static final String ACTION_STATUS = "com.sherwinsleeves.amv.INSTALL_STATUS";
    static final Pattern ASSET = Pattern.compile("AtomsMotionVoid-(\\d+)\\.apk");
    static final Handler ui = new Handler(Looper.getMainLooper());

    static final class Release { int code; String name, notes, apk, page; long size; }
    static Release pending;   // waiting for "install unknown apps" to be allowed

    static SharedPreferences prefs(Activity a) { return a.getSharedPreferences("updates", 0); }
    static boolean auto(Activity a) { return prefs(a).getBoolean("auto", true); }

    static int installedCode(Activity a) {
        try { return a.getPackageManager().getPackageInfo(a.getPackageName(), 0).versionCode; } catch (Exception e) { return 0; }
    }
    static String installedName(Activity a) {
        try { return a.getPackageManager().getPackageInfo(a.getPackageName(), 0).versionName; } catch (Exception e) { return "?"; }
    }

    /** manual: the user asked, so always check, and say so when there's nothing new. */
    static void check(Activity a, boolean manual) {
        SharedPreferences p = prefs(a);
        long now = System.currentTimeMillis();
        if (!manual && (!auto(a) || now - p.getLong("last", 0) < 20L * 3600 * 1000)) return;
        p.edit().putLong("last", now).apply();
        if (manual) Toast.makeText(a, "Checking for updates…", Toast.LENGTH_SHORT).show();
        new Thread(() -> {
            Release r = null; String err = null;
            try { r = latest(); } catch (Exception e) { err = e.getMessage(); }
            final Release rel = r; final String fail = err;
            ui.post(() -> {
                if (a.isFinishing()) return;
                int mine = installedCode(a);
                if (rel != null && rel.code > mine && (manual || rel.code != p.getInt("skip", 0))) offer(a, rel);
                else if (manual) Toast.makeText(a, fail != null ? "Couldn't reach GitHub: " + fail
                        : "You're up to date (version " + installedName(a) + ").", Toast.LENGTH_LONG).show();
            });
        }).start();
    }

    static Release latest() throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(API).openConnection();
        c.setRequestProperty("Accept", "application/vnd.github+json");
        c.setRequestProperty("User-Agent", "atoms-motion-void-app");
        c.setConnectTimeout(15000); c.setReadTimeout(15000);
        if (c.getResponseCode() == 404) return null;   // no release yet
        if (c.getResponseCode() != 200) throw new Exception("HTTP " + c.getResponseCode());
        JSONObject j = new JSONObject(read(c.getInputStream()));
        JSONArray as = j.getJSONArray("assets");
        for (int i = 0; i < as.length(); i++) {
            JSONObject o = as.getJSONObject(i);
            Matcher m = ASSET.matcher(o.getString("name"));
            if (!m.matches()) continue;
            Release r = new Release();
            r.code = Integer.parseInt(m.group(1));
            r.name = j.optString("name", j.optString("tag_name"));
            r.notes = j.optString("body", "").trim();
            r.apk = o.getString("browser_download_url");
            r.size = o.optLong("size", 0);
            r.page = j.optString("html_url");
            return r;
        }
        return null;
    }

    static void offer(Activity a, Release r) {
        String notes = r.notes.replaceAll("(?m)^#+\\s*", "").replaceAll("\\*\\*", "");
        if (notes.length() > 900) notes = notes.substring(0, 900) + "…";
        new AlertDialog.Builder(a, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle("Update available: " + r.name)
            .setMessage((notes.isEmpty() ? "" : notes + "\n\n") + "You have version " + installedName(a) + "."
                + (r.size > 0 ? " Download " + (r.size / 1024 / 1024) + " MB." : ""))
            .setPositiveButton("Update", (d, w) -> start(a, r))
            .setNegativeButton("Later", null)
            .setNeutralButton("Skip this version", (d, w) -> prefs(a).edit().putInt("skip", r.code).apply())
            .show();
    }

    /** Download, then install. First makes sure Android lets this app install its own updates. */
    static void start(Activity a, Release r) {
        if (!a.getPackageManager().canRequestPackageInstalls()) {
            pending = r;
            new AlertDialog.Builder(a, android.R.style.Theme_DeviceDefault_Dialog_Alert)
                .setTitle("Allow updates")
                .setMessage("Android needs your OK for this app to install its own updates. Turn on “Allow from this source”, then come back.")
                .setPositiveButton("Open settings", (d, w) -> a.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName()))))
                .setNegativeButton("Not now", (d, w) -> pending = null)
                .show();
            return;
        }
        pending = null;
        LinearLayout box = new LinearLayout(a);
        box.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (20 * a.getResources().getDisplayMetrics().density);
        box.setPadding(pad, pad, pad, pad / 2);
        TextView label = new TextView(a); label.setText("Downloading " + r.name + "…");
        ProgressBar bar = new ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal); bar.setMax(1000);
        box.addView(label); box.addView(bar);
        boolean[] cancelled = {false};
        AlertDialog dlg = new AlertDialog.Builder(a, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setView(box).setCancelable(false).setNegativeButton("Cancel", (d, w) -> cancelled[0] = true).show();
        new Thread(() -> {
            File f = new File(a.getCacheDir(), "update.apk");
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(r.apk).openConnection();   // GitHub redirects to its file host; https to https is followed
                c.setRequestProperty("User-Agent", "atoms-motion-void-app");
                c.setConnectTimeout(20000); c.setReadTimeout(30000);
                long total = c.getContentLengthLong() > 0 ? c.getContentLengthLong() : r.size, got = 0;
                try (InputStream in = c.getInputStream(); OutputStream out = new FileOutputStream(f)) {
                    byte[] buf = new byte[64 * 1024]; int n;
                    while ((n = in.read(buf)) > 0) {
                        if (cancelled[0]) throw new Exception("cancelled");
                        out.write(buf, 0, n); got += n;
                        if (total > 0) { int pr = (int) (got * 1000 / total); ui.post(() -> bar.setProgress(pr)); }
                    }
                }
                if (total > 0 && got != total) throw new Exception("download incomplete");
                ui.post(() -> { dlg.dismiss(); install(a, f); });
            } catch (Exception e) {
                f.delete();
                ui.post(() -> { dlg.dismiss(); if (!cancelled[0]) Toast.makeText(a, "Update failed: " + e.getMessage(), Toast.LENGTH_LONG).show(); });
            }
        }).start();
    }

    static void install(Activity a, File f) {
        try {
            PackageInstaller pi = a.getPackageManager().getPackageInstaller();
            PackageInstaller.SessionParams sp = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
            sp.setAppPackageName(a.getPackageName());
            int id = pi.createSession(sp);
            try (PackageInstaller.Session s = pi.openSession(id)) {
                try (InputStream in = new FileInputStream(f); OutputStream out = s.openWrite("update.apk", 0, f.length())) {
                    byte[] buf = new byte[64 * 1024]; int n;
                    while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                    s.fsync(out);
                }
                Intent back = new Intent(a, MainActivity.class).setAction(ACTION_STATUS);
                int flags = PendingIntent.FLAG_UPDATE_CURRENT | (android.os.Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);   // the installer adds its status to this intent
                s.commit(PendingIntent.getActivity(a, id, back, flags).getIntentSender());
            }
        } catch (Exception e) {
            Toast.makeText(a, "Couldn't start the installer: " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    /** The installer reporting back (MainActivity.onNewIntent). Returns true if the intent was ours. */
    static boolean onStatus(Activity a, Intent i) {
        if (i == null || !ACTION_STATUS.equals(i.getAction())) return false;
        int st = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (st == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent confirm = i.getParcelableExtra(Intent.EXTRA_INTENT);
            if (confirm != null) a.startActivity(confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));   // Android's "Do you want to update this app?" screen
        } else if (st != PackageInstaller.STATUS_SUCCESS) {
            String msg = i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE);
            if (st != PackageInstaller.STATUS_FAILURE_ABORTED) Toast.makeText(a, "Update not installed" + (msg != null ? ": " + msg : ""), Toast.LENGTH_LONG).show();
        }
        return true;
    }

    /** Back from the "install unknown apps" setting: carry on with the update if it's now allowed. */
    static void resume(Activity a) {
        if (pending != null && a.getPackageManager().canRequestPackageInstalls()) start(a, pending);
    }

    static String read(InputStream in) throws Exception {
        ByteArrayOutputStream b = new ByteArrayOutputStream(); byte[] buf = new byte[16384]; int n;
        while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
        in.close();
        return b.toString("UTF-8");
    }
}
