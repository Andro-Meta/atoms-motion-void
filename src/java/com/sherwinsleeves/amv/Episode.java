package com.sherwinsleeves.amv;

import android.content.Context;
import android.util.Xml;

import org.json.JSONArray;
import org.json.JSONObject;
import org.xmlpull.v1.XmlPullParser;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * One show. The list ships with the app (assets/episodes.json: atomsmotion.com's words and art, the podcast feed's audio,
 * descriptions recovered from the Internet Archive); on each start the podcast feed adds anything newer.
 */
final class Episode {
    static final String FEED = "https://rss.libsyn.com/shows/34652/destinations/83497.xml";
    String id, title, desc, audio, art, date, group = "";   // group: "oldnumbers" = the pre-AMV shows
    int n, dur;   // n = episode number (0 = a special), dur = seconds (0 = unknown)
    boolean special;

    String label() { return special ? title : "AMV " + n + ": " + title; }

    static String showArt = "";

    /** The saved list (last feed check), else the one that came with the app. */
    static List<Episode> load(Context c) {
        List<Episode> bundled;
        try { bundled = parse(new String(read(c.getAssets().open("episodes.json")), "UTF-8")); } catch (Exception e) { bundled = new ArrayList<>(); }
        try {
            List<Episode> saved = parse(new String(read(new FileInputStream(new File(c.getFilesDir(), "episodes.json"))), "UTF-8"));
            java.util.Set<String> have = new java.util.HashSet<>();
            for (Episode e : saved) have.add(e.id);
            for (Episode e : bundled) if (!have.contains(e.id)) saved.add(e);   // shows added in an app update
            return saved;
        } catch (Exception ignored) {}
        return bundled;
    }

    static List<Episode> parse(String json) throws Exception {
        JSONObject o = new JSONObject(json);
        showArt = o.optString("art");
        List<Episode> out = new ArrayList<>();
        JSONArray a = o.getJSONArray("episodes");
        for (int i = 0; i < a.length(); i++) {
            JSONObject x = a.getJSONObject(i);
            Episode e = new Episode();
            e.id = x.getString("id"); e.n = x.isNull("n") ? 0 : x.optInt("n"); e.title = x.optString("title"); e.desc = x.optString("desc");
            e.audio = x.optString("audio"); e.art = x.optString("art", showArt); e.date = x.optString("date"); e.dur = x.optInt("dur");
            e.special = x.optBoolean("special");
            e.group = x.optString("group");
            out.add(e);
        }
        return out;
    }

    static void save(Context c, List<Episode> eps) {
        try {
            JSONArray a = new JSONArray();
            for (Episode e : eps)
                a.put(new JSONObject().put("id", e.id).put("n", e.special ? JSONObject.NULL : (Object) e.n).put("title", e.title).put("desc", e.desc)
                        .put("audio", e.audio).put("art", e.art).put("date", e.date).put("dur", e.dur).put("special", e.special).put("group", e.group));
            try (FileOutputStream f = new FileOutputStream(new File(c.getFilesDir(), "episodes.json"))) {
                f.write(new JSONObject().put("art", showArt).put("episodes", a).toString().getBytes("UTF-8"));
            }
        } catch (Exception ignored) {}
    }

    static final Pattern NUM = Pattern.compile("AMV\\s*(?:#\\s*)?(\\d+)", Pattern.CASE_INSENSITIVE);   // "AMV 14", "AMV #14": one way to match spaces (no \s*#?\s* backtracking)

    /** A feed title after its "AMV 14:" prefix (the whole title when it has none). Found with NUM once, then cut:
     *  no backtracking pattern over text from the network (CodeQL java/polynomial-redos). */
    static String afterNum(String t) {
        Matcher m = NUM.matcher(t);
        return m.find() ? t.substring(m.end()).replaceFirst("^\\s*[:\\-–]?\\s*", "") : t;
    }

    static String key(String t) { return afterNum(t).toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]", ""); }

    /** New shows from the podcast feed (episodes not yet listed, specials not yet listed). true = the list changed. */
    static boolean update(Context c, List<Episode> eps) {
        try {
            HttpURLConnection h = (HttpURLConnection) new URL(FEED).openConnection();
            h.setConnectTimeout(10000); h.setReadTimeout(20000);
            XmlPullParser p = Xml.newPullParser();
            try (InputStream in = h.getInputStream()) {
                p.setInput(in, null);
                boolean item = false, changed = false;
                String tag = null, title = "", desc = "", audio = "", img = "", date = "", dur = "";
                for (int ev = p.getEventType(); ev != XmlPullParser.END_DOCUMENT; ev = p.next()) {
                    if (ev == XmlPullParser.START_TAG) {
                        tag = p.getName();   // the parser is namespace-aware: <itunes:title> also reads as "title"
                        if (!p.getNamespace().isEmpty() && !"duration".equals(tag)) tag = null;
                        if ("item".equals(tag)) { item = true; title = desc = audio = img = date = dur = ""; }
                        else if (item && "enclosure".equals(tag)) audio = p.getAttributeValue(null, "url");
                        else if (item && "image".equals(p.getName()) && p.getAttributeValue(null, "href") != null) img = p.getAttributeValue(null, "href");
                    } else if (ev == XmlPullParser.TEXT && item && tag != null) {
                        String t = p.getText();
                        if ("title".equals(tag)) title += t;
                        else if ("description".equals(tag)) desc += t;
                        else if ("pubDate".equals(tag)) date += t;
                        else if ("duration".equals(tag)) dur += t;
                    } else if (ev == XmlPullParser.END_TAG) {
                        if ("item".equals(p.getName())) {
                            item = false;
                            if (!audio.isEmpty() && add(eps, title.trim(), desc, audio, img, date, dur)) changed = true;
                        }
                        tag = null;
                    }
                }
                if (changed) save(c, eps);
                return changed;
            }
        } catch (Exception e) { return false; }
    }

    static boolean add(List<Episode> eps, String title, String desc, String audio, String img, String date, String dur) {
        Matcher m = NUM.matcher(title);
        int n = m.find() ? Integer.parseInt(m.group(1)) : 0;
        String k = key(title);
        for (Episode e : eps) if (n > 0 ? !e.special && e.n == n : e.special && key(e.title).equals(k) || k.length() > 8 && key(e.title).contains(k)) return false;
        Episode e = new Episode();
        e.n = n; e.special = n == 0;
        e.title = n > 0 ? afterNum(title).replaceAll("^\"|\"$", "") : title;
        e.desc = android.text.Html.fromHtml(desc, 0).toString().trim();
        e.audio = audio; e.art = img.isEmpty() ? showArt : img; e.date = date; e.dur = seconds(dur);
        e.id = n > 0 ? "amv:" + n : "amv:" + k.substring(0, Math.min(40, k.length()));
        if (n > 0) {   // in number order among the episodes
            int i = 0;
            while (i < eps.size() && !eps.get(i).special && eps.get(i).n < n) i++;
            eps.add(i, e);
        } else eps.add(e);   // specials: the newest last
        return true;
    }

    static int seconds(String d) {
        try { int s = 0; for (String p : d.trim().split(":")) s = s * 60 + Integer.parseInt(p.trim()); return s; } catch (Exception e) { return 0; }
    }

    static byte[] read(InputStream in) throws java.io.IOException {
        java.io.ByteArrayOutputStream b = new java.io.ByteArrayOutputStream();
        byte[] buf = new byte[16384];
        for (int r; (r = in.read(buf)) > 0; ) b.write(buf, 0, r);
        in.close();
        return b.toByteArray();
    }

    static String clock(int sec) {
        int h = sec / 3600, m = sec / 60 % 60, s = sec % 60;
        return h > 0 ? String.format(Locale.US, "%d:%02d:%02d", h, m, s) : String.format(Locale.US, "%d:%02d", m, s);
    }
}
