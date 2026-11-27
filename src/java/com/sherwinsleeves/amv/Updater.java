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
 * this app's, it offers the update with the release notes. "Update" downloads it with Android's download service; then
 * "Install" opens Downloads, where tapping the file starts Android's installer, which asks the user to confirm.
 * Android only accepts it if it's signed with the same key.
 * Deliberately NOT installing it ourselves: an app holding REQUEST_INSTALL_PACKAGES that downloads APKs was blocked by
 * Play Protect as "harmful" (tested 2026-11-26: same build with the in-app installer blocked, without it installed).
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
        new Thread(() -> {
            Release r = null; String err = null;
            try { r = latest(); } catch (Exception e) { err = e.getMessage(); }
            final Release rel = r; final String fail = err;
            ui.post(() -> {
                if (a.isFinishing()) return;
                int mine = installedCode(a);
                if (rel != null && rel.code > mine && (manual || rel.code != p.getInt("skip", 0))) offer(a, rel);
                else if (manual) {   // asked by hand: always answer, and say whether automatic checks are on
                    boolean on = auto(a);
                    new AlertDialog.Builder(a, android.R.style.Theme_DeviceDefault_Dialog_Alert)
                        .setTitle(fail != null ? "Couldn't check" : "You're up to date")
                        .setMessage((fail != null ? "GitHub couldn't be reached (" + fail + "). Try again when you're online."
                            : "Version " + installedName(a) + " is the latest.") + "\n\nAutomatic checks are " + (on ? "on (once a day at most)." : "off."))
                        .setPositiveButton("OK", null)
                        .setNeutralButton(on ? "Turn off automatic checks" : "Turn on automatic checks", (d, w) -> prefs(a).edit().putBoolean("auto", !on).apply())
                        .show();
                }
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

    /** Download with Android's download service (progress shown here and in the notification shade). When it's done,
        "Install" opens Downloads, where tapping the file starts Android's installer. Installing from Downloads is
        Android's own flow, so this app never needs the "install apps" permission. */
    static void start(Activity a, Release r) {
        android.app.DownloadManager dm = (android.app.DownloadManager) a.getSystemService(android.content.Context.DOWNLOAD_SERVICE);
        String file = "AtomsMotionVoid-" + r.code + ".apk";
        long id;
        try {
            id = dm.enqueue(new android.app.DownloadManager.Request(Uri.parse(r.apk))
                .setTitle("Atoms, Motion & the Void " + r.name).setDescription("App update")
                .setMimeType("application/vnd.android.package-archive")
                .setNotificationVisibility(android.app.DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(android.os.Environment.DIRECTORY_DOWNLOADS, file));
        } catch (Exception e) { Toast.makeText(a, "Couldn't start the download: " + e.getMessage(), Toast.LENGTH_LONG).show(); return; }
        LinearLayout box = new LinearLayout(a);
        box.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) (20 * a.getResources().getDisplayMetrics().density);
        box.setPadding(pad, pad, pad, pad / 2);
        TextView label = new TextView(a); label.setText("Downloading " + r.name + "…");
        ProgressBar bar = new ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal); bar.setMax(1000);
        box.addView(label); box.addView(bar);
        AlertDialog dlg = new AlertDialog.Builder(a, android.R.style.Theme_DeviceDefault_Dialog_Alert).setView(box)
            .setNegativeButton("Hide", null).show();   // the download carries on; its notification says when it's done
        Runnable poll = new Runnable() { public void run() {
            if (!dlg.isShowing() || a.isFinishing()) return;
            try (android.database.Cursor c = dm.query(new android.app.DownloadManager.Query().setFilterById(id))) {
                if (c == null || !c.moveToFirst()) { dlg.dismiss(); return; }
                int st = c.getInt(c.getColumnIndexOrThrow(android.app.DownloadManager.COLUMN_STATUS));
                long got = c.getLong(c.getColumnIndexOrThrow(android.app.DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR));
                long all = c.getLong(c.getColumnIndexOrThrow(android.app.DownloadManager.COLUMN_TOTAL_SIZE_BYTES));
                if (all > 0) bar.setProgress((int) (got * 1000 / all));
                if (st == android.app.DownloadManager.STATUS_SUCCESSFUL) { dlg.dismiss(); ready(a, r, file); return; }
                if (st == android.app.DownloadManager.STATUS_FAILED) { dlg.dismiss(); Toast.makeText(a, "The download failed. Try again later.", Toast.LENGTH_LONG).show(); return; }
            }
            ui.postDelayed(this, 300);
        } };
        ui.post(poll);
    }
    static void ready(Activity a, Release r, String file) {
        new AlertDialog.Builder(a, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle(r.name + " downloaded")
            .setMessage("Tap Install, then tap " + file + " in Downloads. Android will ask you to confirm the update."
                + "\n\nThe first time, Android may ask you to allow installs from Files; your listening progress stays as it is.")
            .setPositiveButton("Install", (d, w) -> {
                try { a.startActivity(new Intent(android.app.DownloadManager.ACTION_VIEW_DOWNLOADS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
                catch (Exception e) { Toast.makeText(a, "Open your Downloads and tap " + file, Toast.LENGTH_LONG).show(); }
            })
            .setNegativeButton("Later", null).show();
    }
    static boolean onStatus(Activity a, Intent i) { return false; }
    static void resume(Activity a) { }

    static String read(InputStream in) throws Exception {
        ByteArrayOutputStream b = new ByteArrayOutputStream(); byte[] buf = new byte[16384]; int n;
        while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
        in.close();
        return b.toString("UTF-8");
    }
}
