package com.sherwinsleeves.amv;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.SharedPreferences;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;

import java.util.ArrayList;
import java.util.List;

/**
 * Plays one show at a time with a MediaPlayer, in the foreground (a notification with -15 / play-pause / +30), so it keeps
 * going with the screen off. Remembers where each show stopped (every few seconds) and which ones were heard; at the end of
 * one, the next in the same list (episodes / specials) starts.
 */
public final class PlayerService extends Service implements MediaPlayer.OnPreparedListener, MediaPlayer.OnCompletionListener, MediaPlayer.OnErrorListener {
    static final String TOGGLE = "toggle", BACK = "back", FWD = "fwd", PREV = "prev", NEXT = "next", RESUME = "resume";   // RESUME: play pressed in the car while the player was stopped
    static PlayerService current;          // the activity talks to this directly (same process)
    static Runnable onChange;              // the activity's redraw, run on the main thread when anything changes

    final Handler ui = new Handler(Looper.getMainLooper());
    MediaPlayer mp;
    List<Episode> queue = new ArrayList<>();
    int at = -1;
    boolean prepared, wantPlay;
    float speed = 1f;
    SharedPreferences prefs;
    android.media.session.MediaSession session;   // lock screen, Bluetooth and headphone buttons

    @Override public void onCreate() {
        super.onCreate();
        current = this;
        prefs = getSharedPreferences("amv", MODE_PRIVATE);
        session = new android.media.session.MediaSession(this, "amv");
        session.setCallback(new android.media.session.MediaSession.Callback() {
            @Override public void onPlay() { if (!playing()) toggle(); }
            @Override public void onPause() { if (playing()) toggle(); }
            @Override public void onSkipToNext() { log("button: next"); skip(1); }   // the lock screen and shade (headphones: below)
            @Override public void onSkipToPrevious() { log("button: previous"); skip(-1); }
            @Override public void onFastForward() { seekBy(30); }
            @Override public void onRewind() { seekBy(-15); }
            @Override public void onCustomAction(String a, android.os.Bundle b) { if (BACK.equals(a)) seekBy(-15); else if (FWD.equals(a)) seekBy(30); }
            @Override public void onSeekTo(long ms) { seekTo((int) ms); }
            /** Earbuds, headphones and car buttons arrive as key presses: their next / previous do what the Sound menu
             *  says (a stray tap on an earbud once jumped AMV 18 to 19 with 8 minutes left). The lock screen's arrows
             *  don't come through here and still change the show. */
            @Override public boolean onMediaButtonEvent(Intent i) {
                android.view.KeyEvent k = i.getParcelableExtra(Intent.EXTRA_KEY_EVENT);
                int c = k == null ? 0 : k.getKeyCode();
                if (c != android.view.KeyEvent.KEYCODE_MEDIA_NEXT && c != android.view.KeyEvent.KEYCODE_MEDIA_PREVIOUS) return super.onMediaButtonEvent(i);
                if (k.getAction() == android.view.KeyEvent.ACTION_DOWN && k.getRepeatCount() == 0) {
                    boolean next = c == android.view.KeyEvent.KEYCODE_MEDIA_NEXT; int m = budButtons();
                    log("button: " + (next ? "next" : "previous") + " (headphones) -> " + BUD_LOG[m]);
                    if (m == BUDS_SEEK) seekBy(next ? 30 : -15); else if (m == BUDS_SHOWS) skip(next ? 1 : -1);
                }
                return true;
            }
        });
        // play from the car after Android has closed the player: the key goes to MediaButton, which starts us again
        // mutable: Android fills the key in (immutable, the key arrived as null and play did nothing: 3.17.3)
        session.setMediaButtonReceiver(PendingIntent.getBroadcast(this, 0, new Intent(Intent.ACTION_MEDIA_BUTTON).setClass(this, MediaButton.class), android.os.Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0));
        session.setActive(true);
        registerReceiver(noisy, new android.content.IntentFilter(android.media.AudioManager.ACTION_AUDIO_BECOMING_NOISY));
        ui.post(tick);
        ui.post(soundTick);
    }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public int onStartCommand(Intent i, int flags, int id) {
        foreground();
        String a = i == null ? null : i.getAction();
        if (TOGGLE.equals(a)) toggle();
        else if (RESUME.equals(a)) resume();
        else if (BACK.equals(a)) seekBy(-15);
        else if (FWD.equals(a)) seekBy(30);
        else if (PREV.equals(a)) skip(-1);
        else if (NEXT.equals(a)) skip(1);
        return START_NOT_STICKY;
    }

    Episode now() { return at >= 0 && at < queue.size() ? queue.get(at) : null; }
    boolean playing() { return mp != null && prepared && mp.isPlaying(); }
    int pos() { return mp != null && prepared ? mp.getCurrentPosition() : (now() == null ? 0 : savedPos(now())); }
    int dur() { return mp != null && prepared ? mp.getDuration() : (now() == null ? 0 : now().dur * 1000); }

    /** Changes when a show is heard or started (so the list redraws then, not every second). */
    static int heardCount(android.content.Context c) { return c.getSharedPreferences("amv", MODE_PRIVATE).getAll().size(); }

    int savedPos(Episode e) { return prefs.getInt("pos_" + e.id, 0); }
    boolean heard(Episode e) { return prefs.getBoolean("done_" + e.id, false); }

    /** Play list[index], from where it last stopped. */
    void play(List<Episode> list, int index) {
        save();
        queue = new ArrayList<>(list);
        at = index;
        start();
    }

    /** Play list[index] from a given second (the Sound test spots). */
    void playAt(List<Episode> list, int index, int sec) {
        save();
        queue = new ArrayList<>(list);
        at = index;
        prefs.edit().putInt("pos_" + now().id, Math.max(1, sec) * 1000).apply();
        start();
    }

    boolean ended;   // the last show played to its end (or Autoplay is off): the player is idle, not loading

    void start() {
        Episode e = now();
        if (e == null) return;
        log("start " + e.id + (Downloads.local(this, e) != null ? " (downloaded)" : " (streamed)"));
        if (mp != null) { mp.release(); mp = null; }
        if (boost != null) { try { boost.release(); } catch (Exception ignored) {} boost = null; }
        prepared = false; ended = false; wantPlay = true; fading = 0; lastSec = -1; userSeek = -1;
        mp = new MediaPlayer();
        mp.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
        mp.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK);
        mp.setOnPreparedListener(this); mp.setOnCompletionListener(this); mp.setOnErrorListener(this);
        java.io.File f = Downloads.local(this, e);   // offline copy when there is one
        try { mp.setDataSource(f != null ? f.getPath() : e.audio); mp.prepareAsync(); } catch (Exception x) { onError(mp, 0, 0); return; }
        prefs.edit().putString("last", e.id).apply();
        foreground();
        changed();
    }

    @Override public void onPrepared(MediaPlayer m) {
        prepared = true;
        Episode e = now();
        int p = e == null ? 0 : savedPos(e);
        if (p > 0 && p < m.getDuration() - 15000) m.seekTo(p);
        applySpeed();
        vol = baseVolume(); m.setVolume(vol, vol);
        if (wantPlay && focus()) m.start();
        foreground(); changed();
    }

    @Override public void onCompletion(MediaPlayer m) {
        Episode e = now();
        log("end of " + (e == null ? "?" : e.id) + " at " + (prepared ? m.getCurrentPosition() / 1000 : -1) + " s; autoplay " + autoNext() + ", next " + (at + 1 < queue.size() ? queue.get(at + 1).id : "none"));
        if (e != null) prefs.edit().putBoolean("done_" + e.id, true).remove("pos_" + e.id).apply();
        if (autoNext() && at + 1 < queue.size()) { at++; start(); }   // on to the next show unless Autoplay is off (player switch)
        else { prepared = false; ended = true; changed(); stopForeground(STOP_FOREGROUND_DETACH); }   // stopped at the end: Play starts this show again
    }

    @Override public boolean onError(MediaPlayer m, int what, int extra) {
        log("error " + what + "/" + extra + " in " + (now() == null ? "?" : now().id));
        prepared = false; wantPlay = false;
        ui.post(() -> android.widget.Toast.makeText(this, now() == null || Downloads.local(this, now()) == null ? "Couldn't play this show - check the internet connection, or download it for offline listening." : "Couldn't play the downloaded copy.", android.widget.Toast.LENGTH_LONG).show());
        changed();
        return true;
    }

    /** Carry on with the last show from where it stopped (nothing loaded yet: load it first). */
    void resume() {
        if (now() == null) {
            List<Episode> all = Episode.load(this); String last = prefs.getString("last", "");
            for (int i = 0; i < all.size(); i++) if (all.get(i).id.equals(last)) { play(all, i); return; }
            return;
        }
        if (!playing()) toggle();
    }

    void toggle() {
        resumeAfterCall = false;
        if (ended || mp == null) { if (now() != null) start(); return; }   // nothing loaded, or the show has ended: (re)start it
        if (!prepared) return;   // still loading
        if (mp.isPlaying()) { mp.pause(); save(); dropFocus(); } else if (focus()) { mp.start(); applySpeed(); }
        foreground(); changed();
    }

    // ---- Sharing the speaker with calls, videos and other apps (audio focus) ----
    // A call or alarm (brief loss): pause, then carry on from 5 s back when it ends. Another app taking over for good
    // (YouTube, music): pause and stay paused, place saved. A navigation voice or notification: ignored, the show
    // carries on at full volume (Michael's choice).
    // Headphones or Bluetooth disconnecting: pause. A screen that's off changes nothing.
    android.media.AudioFocusRequest focusReq;
    boolean resumeAfterCall;

    final android.media.AudioManager.OnAudioFocusChangeListener onFocus = change -> ui.post(() -> {
        if (change == android.media.AudioManager.AUDIOFOCUS_LOSS) {
            resumeAfterCall = false;
            if (playing()) { mp.pause(); save(); foreground(); changed(); }
            dropFocus();
        } else if (change == android.media.AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
            if (playing()) { mp.pause(); save(); resumeAfterCall = true; foreground(); changed(); }
        } else if (change == android.media.AudioManager.AUDIOFOCUS_GAIN) {
            if (resumeAfterCall && mp != null && prepared) {
                resumeAfterCall = false;
                mp.seekTo(Math.max(0, mp.getCurrentPosition() - 5000));   // a few seconds back, to pick the thread up again
                mp.start(); applySpeed(); foreground(); changed();
            }
        }
    });

    boolean focus() {
        android.media.AudioManager am = (android.media.AudioManager) getSystemService(AUDIO_SERVICE);
        if (focusReq == null) focusReq = new android.media.AudioFocusRequest.Builder(android.media.AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                // true: Android passes "duck for a navigation voice" to us instead of lowering the volume itself, and we ignore it
                .setWillPauseWhenDucked(true).setOnAudioFocusChangeListener(onFocus, ui).build();
        return am.requestAudioFocus(focusReq) == android.media.AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
    }
    void dropFocus() { if (focusReq != null) ((android.media.AudioManager) getSystemService(AUDIO_SERVICE)).abandonAudioFocusRequest(focusReq); }

    final android.content.BroadcastReceiver noisy = new android.content.BroadcastReceiver() {
        @Override public void onReceive(android.content.Context c, Intent i) { if (playing()) { resumeAfterCall = false; mp.pause(); save(); foreground(); changed(); } }
    };

    void seekBy(int sec) { if (mp != null && prepared) { int ms = Math.max(0, Math.min(mp.getDuration() - 1000, mp.getCurrentPosition() + sec * 1000)); mp.seekTo(ms); userSeek = ms / 1000.0; save(); foreground(); changed(); } }
    void seekTo(int ms) { if (mp != null && prepared) { mp.seekTo(ms); userSeek = ms / 1000.0; save(); foreground(); changed(); } }
    void skip(int d) { int n = at + d; if (n >= 0 && n < queue.size()) { save(); at = n; start(); } }

    void setSpeed(float s) { speed = s; applySpeed(); changed(); }
    void applySpeed() {
        if (mp == null || !prepared) return;
        try { boolean was = mp.isPlaying(); mp.setPlaybackParams(mp.getPlaybackParams().setSpeed(speed)); if (!was) mp.pause(); } catch (Exception ignored) {}
    }

    /** Where it stopped; near the end counts as heard. */
    void save() {
        Episode e = now();
        if (e == null || mp == null || !prepared) return;
        int p = mp.getCurrentPosition(), d = mp.getDuration();
        SharedPreferences.Editor ed = prefs.edit();
        if (d > 0 && p > d - 30000) ed.putBoolean("done_" + e.id, true).remove("pos_" + e.id);
        else if (p > 5000) ed.putInt("pos_" + e.id, p);
        ed.putLong("seen_" + e.id, System.currentTimeMillis());   // when it was last heard (Where was I?)
        ed.apply();
    }

    final Runnable tick = new Runnable() { public void run() { if (playing()) { save(); changed(); } ui.postDelayed(this, 1000); } };

    // ---- Sound (sleep listening): assets/sound.json, built by research/make_sound.py ----
    // per episode: g = dB that brings Sherwin's voice to the same level in every episode; m = music stretches
    // [start s, end s, skipFrom s, skipTo s (-1 = can't skip), sung 0/1, Sherwin sings 0/1, turn-down dB]
    static final int PLAY_ALL = 0, SKIP_ALL = 1, SKIP_SUNG = 2, SKIP_OTHERS = 3;   // prefs "music_mode"
    static final String[] MUSIC_MODES = {"Play all music, turned down to Sherwin's voice", "Skip all music", "Skip songs with singing", "Skip songs not sung by Sherwin"};
    org.json.JSONObject sound;
    android.media.audiofx.LoudnessEnhancer boost;
    float vol = 1f; int fading;            // fading: 0 none, >0 ticks left fading out before the jump
    double jumpTo = -1, lastSec = -1, userSeek = -1;
    long settle;                           // just after a jump the player can still report the old position for a moment   // userSeek: where you last jumped to yourself (that song is left alone)

    org.json.JSONObject soundFor(Episode e) {
        try {
            if (sound == null) try (java.io.InputStream in = getAssets().open("sound.json")) { sound = new org.json.JSONObject(new String(Episode.read(in), "UTF-8")); }
            return e == null || prefs.getBoolean("sound_off", false) ? null : sound.optJSONObject(e.id);   // sound_off: the test screen's "as published" comparison
        } catch (Exception x) { sound = new org.json.JSONObject(); return null; }
    }
    int musicMode() { return prefs.getInt("music_mode", PLAY_ALL); }
    static final int BUDS_SEEK = 0, BUDS_SHOWS = 1, BUDS_OFF = 2;   // prefs "bud_buttons": what headphones' next / previous do
    static final String[] BUD_LOG = {"+30 s / -15 s", "next / previous show", "ignored"};
    int budButtons() { return prefs.getInt("bud_buttons", BUDS_SEEK); }
    boolean autoNext() { return prefs.getBoolean("auto_next", true); }   // Autoplay: on by default
    boolean evenVolume() { return prefs.getBoolean("even_volume", true); }

    /** This episode's level: quiet ones boosted (LoudnessEnhancer), loud ones cut (player volume). */
    float baseVolume() {
        org.json.JSONObject s = soundFor(now());
        double g = s == null || !evenVolume() ? 0 : s.optDouble("g", 0);
        try {
            if (boost == null && mp != null && prepared) boost = new android.media.audiofx.LoudnessEnhancer(mp.getAudioSessionId());
            if (boost != null) { boost.setTargetGain((int) Math.round(Math.max(0, g) * 100)); boost.setEnabled(g > 0); }
        } catch (Exception ignored) {}
        return (float) Math.pow(10, Math.min(0, g) / 20);
    }

    /** Every 200 ms while playing: turn music down, or fade out and jump over it, as the Sound menu says. */
    final Runnable soundTick = new Runnable() { public void run() {
        try { if (playing()) follow(); } catch (Exception x) { android.util.Log.w("amvsound", "follow failed", x); }   // never silently: a failure here means no skips
        ui.postDelayed(this, 200);
    } };

    void follow() {
        double t = mp.getCurrentPosition() / 1000.0, prev = lastSec; lastSec = t;
        if (now() != null && !java.util.Arrays.equals(songAt(now(), t), sentSong)) metadata(now());   // a song began or ended: tell the car
        float base = baseVolume(), target = base;
        if (fading > 0) {                                   // fading out (1 s), then jump, then fade back in
            if (--fading == 0) { mp.seekTo((int) (jumpTo * 1000)); lastSec = jumpTo; vol = 0f; settle = System.currentTimeMillis() + 1500; }
            else { vol = base * fading / 5f; mp.setVolume(vol, vol); return; }
        }
        org.json.JSONObject s = soundFor(now());
        org.json.JSONArray m = s == null ? null : s.optJSONArray("m");
        int mode = musicMode();
        for (int i = 0; m != null && i < m.length(); i++) {
            org.json.JSONArray r = m.optJSONArray(i);
            double a = r.optDouble(0), z = r.optDouble(1), from = r.optDouble(2), to = r.optDouble(3);
            boolean sung = r.optInt(4) == 1, his = r.optInt(5) == 1;
            boolean skip = from >= 0 && (mode == SKIP_ALL || mode == SKIP_SUNG && sung || mode == SKIP_OTHERS && sung && !his);
            // only when playback runs into the skip by itself: a jump you make into a song is left alone
            // skip whenever playback is inside a skippable stretch (also when you resume there or switch the setting on
            // mid-song), unless you jumped into this stretch yourself
            if (skip && t >= from && t < to - 2 && !(userSeek >= 0 && userSeek >= a - 2 && userSeek < z) && System.currentTimeMillis() > settle) { android.util.Log.i("amvsound", "skip " + now().id + " " + t + " -> " + to); jumpTo = to; fading = 5; return; }
            if (t >= a - 2 && t < z) target = base * (float) Math.pow(10, -r.optDouble(6, 0) / 20);   // 2 s early, to meet a loud start
        }
        vol += (target - vol) * (target < vol ? 0.35f : 0.15f);   // down in about a second, back up in about two
        mp.setVolume(vol, vol);
    }
    int ticks;

    /** The play history in logcat (tag amvplay): what started, ended, failed or was skipped, and by which button. */
    static void log(String s) { android.util.Log.i("amvplay", s); }

    // What a car stereo, the lock screen and a watch show (over Bluetooth AVRCP: title, artist, album, genre, track number;
    // newer cars also take the picture). The episode's art loads once in the background, then the metadata is sent again with it.
    Images images; android.graphics.Bitmap art; String artFor = ""; int shows;
    org.json.JSONObject music; String[] sentSong;
    /** [artist, song] if a named song from music.json plays at t: its minute lies in one of sound.json's music stretches
     *  (128 of 129 timed songs do), and t is inside that stretch. Else null. */
    String[] songAt(Episode e, double t) {
        try {
            if (music == null) try (java.io.InputStream in = getAssets().open("music.json")) { music = new org.json.JSONObject(new String(Episode.read(in), "UTF-8")); }
            if (sound == null) soundFor(e);
            org.json.JSONArray l = music.optJSONArray(e.id), st = sound.optJSONObject(e.id) == null ? null : sound.optJSONObject(e.id).optJSONArray("m");
            for (int i = 0; l != null && st != null && i < l.length(); i++) {
                org.json.JSONArray s = l.getJSONArray(i);
                if (s.isNull(1) || s.isNull(2)) continue;
                String[] mm = s.getString(2).split(":"); int x = Integer.parseInt(mm[0]) * 60 + Integer.parseInt(mm[1]);
                for (int j = 0; j < st.length(); j++) { org.json.JSONArray r = st.getJSONArray(j);
                    if (r.getDouble(0) - 5 <= x && x < r.getDouble(1) && t >= r.getDouble(0) && t < r.getDouble(1)) return new String[]{s.getString(0), s.getString(1)}; }
            }
        } catch (Exception x) { music = new org.json.JSONObject(); }
        return null;
    }

    void metadata(Episode e) {
        String[] song = sentSong = songAt(e, pos() / 1000.0);   // while a named song plays the car shows it; the album still says which show
        android.media.MediaMetadata.Builder m = new android.media.MediaMetadata.Builder()
                .putString(android.media.MediaMetadata.METADATA_KEY_TITLE, song != null ? song[1] : e.title)   // the number goes in the track number
                .putString(android.media.MediaMetadata.METADATA_KEY_DISPLAY_TITLE, song != null ? song[1] : e.title)
                .putString(android.media.MediaMetadata.METADATA_KEY_ARTIST, song != null ? song[0] : "Sherwin Sleeves")
                .putString(android.media.MediaMetadata.METADATA_KEY_ALBUM, "Atoms, Motion, and the Void")   // "and", not "&": a car showed NO TITLE for the "&" version
                .putString(android.media.MediaMetadata.METADATA_KEY_ALBUM_ARTIST, "Sean Hurley")
                .putString(android.media.MediaMetadata.METADATA_KEY_GENRE, "RadioGhost.com")
                .putLong(android.media.MediaMetadata.METADATA_KEY_DURATION, dur());
        if (e.n > 0) {
            if (shows == 0) for (Episode x : Episode.load(this)) shows = Math.max(shows, x.n);   // the newest show's number: "21/131"
            m.putLong(android.media.MediaMetadata.METADATA_KEY_TRACK_NUMBER, e.n).putLong(android.media.MediaMetadata.METADATA_KEY_NUM_TRACKS, shows);
        }
        if (e.art != null && e.art.equals(artFor) && art != null) m.putBitmap(android.media.MediaMetadata.METADATA_KEY_ALBUM_ART, art).putBitmap(android.media.MediaMetadata.METADATA_KEY_DISPLAY_ICON, art);
        session.setMetadata(m.build());
        if (e.art != null && !e.art.isEmpty() && !e.art.equals(artFor)) {
            final String url = artFor = e.art; art = null;
            if (images == null) images = new Images(this);
            images.pool.execute(() -> { android.graphics.Bitmap b = images.load(url, 320);
                ui.post(() -> { if (url.equals(artFor) && b != null) { art = b; Episode now = now(); if (now != null && url.equals(now.art)) metadata(now); } }); });
        }
    }

    void changed() { if (onChange != null) ui.post(onChange); }

    void foreground() {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        nm.createNotificationChannel(new NotificationChannel("play", "Playing", NotificationManager.IMPORTANCE_LOW));
        Episode e = now();
        session.setPlaybackState(new android.media.session.PlaybackState.Builder()
                .setActions(android.media.session.PlaybackState.ACTION_PLAY | android.media.session.PlaybackState.ACTION_PAUSE | android.media.session.PlaybackState.ACTION_PLAY_PAUSE
                        | android.media.session.PlaybackState.ACTION_SKIP_TO_NEXT | android.media.session.PlaybackState.ACTION_SKIP_TO_PREVIOUS | android.media.session.PlaybackState.ACTION_SEEK_TO
                        | android.media.session.PlaybackState.ACTION_FAST_FORWARD | android.media.session.PlaybackState.ACTION_REWIND)
                // Android 13+ builds the shade / lock-screen player from the session: prev, play, next + these two
                .addCustomAction(new android.media.session.PlaybackState.CustomAction.Builder(BACK, "Back 15 s", android.R.drawable.ic_media_rew).build())
                .addCustomAction(new android.media.session.PlaybackState.CustomAction.Builder(FWD, "Forward 30 s", android.R.drawable.ic_media_ff).build())
                .setState(playing() ? android.media.session.PlaybackState.STATE_PLAYING : android.media.session.PlaybackState.STATE_PAUSED, pos(), playing() ? speed : 0f).build());
        if (e != null) metadata(e);
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        Notification n = new Notification.Builder(this, "play")
                .setSmallIcon(android.R.drawable.ic_media_play)
                .setContentTitle(e == null ? "Atoms, Motion & the Void" : e.title)
                .setContentText("Atoms, Motion & the Void")
                .setContentIntent(open).setOngoing(playing())
                .addAction(action(android.R.drawable.ic_media_previous, "Previous", PREV, 4))
                .addAction(action(android.R.drawable.ic_media_rew, "Back 15 s", BACK, 1))
                .addAction(action(playing() ? android.R.drawable.ic_media_pause : android.R.drawable.ic_media_play, playing() ? "Pause" : "Play", TOGGLE, 2))
                .addAction(action(android.R.drawable.ic_media_ff, "Forward 30 s", FWD, 3))
                .addAction(action(android.R.drawable.ic_media_next, "Next", NEXT, 5))
                .setStyle(new Notification.MediaStyle().setMediaSession(session.getSessionToken()).setShowActionsInCompactView(1, 2, 3))
                .build();
        try {
            if (android.os.Build.VERSION.SDK_INT >= 29) startForeground(1, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
            else startForeground(1, n);
        } catch (RuntimeException x) { log("not allowed in the foreground: " + x); }   // never crash the app over it (it did, 3 times, at the start of the next show)
        // paused: the notification stays, but can be swiped away. Still loading a show that's about to play counts as
        // playing: leaving the foreground then (the next show, screen off) meant Android refused it back when it was ready
        if (!playing() && !(wantPlay && !prepared && !ended)) stopForeground(STOP_FOREGROUND_DETACH);
    }

    Notification.Action action(int icon, String label, String a, int code) {
        return new Notification.Action.Builder(android.graphics.drawable.Icon.createWithResource(this, icon), label, act(a, code)).build();
    }

    PendingIntent act(String a, int code) {
        return PendingIntent.getService(this, code, new Intent(this, PlayerService.class).setAction(a), PendingIntent.FLAG_IMMUTABLE);
    }

    @Override public void onDestroy() {
        save();
        ui.removeCallbacks(tick); ui.removeCallbacks(soundTick);   // both: a sound tick left running asked a released player isPlaying() 5 times a second
        try { unregisterReceiver(noisy); } catch (Exception ignored) {}
        dropFocus();
        if (mp != null) { mp.release(); mp = null; }
        session.release();
        if (current == this) current = null;
        super.onDestroy();
    }
}
