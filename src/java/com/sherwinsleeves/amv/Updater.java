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
 * this app's, it offers the update with the release notes. "Update" opens the APK's link, so the browser downloads it
 * and Android's installer asks the user to confirm; Android only accepts it if it's signed with the same key.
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

    /** Hand the APK to the browser: it downloads it and Android's installer takes it from there (the browser has the
        "install apps" permission, so this app doesn't need it, and Play Protect doesn't treat it as an app installer). */
    static void start(Activity a, Release r) {
        try { a.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(r.apk)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
        catch (Exception e) { Toast.makeText(a, "Couldn't open the download: " + e.getMessage(), Toast.LENGTH_LONG).show(); }
        Toast.makeText(a, "Downloading " + r.name + ". When it finishes, tap it to install.", Toast.LENGTH_LONG).show();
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
