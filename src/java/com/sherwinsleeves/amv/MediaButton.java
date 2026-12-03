package com.sherwinsleeves.amv;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** A car (or headphones) pressing play while the player isn't running, e.g. when Bluetooth reconnects after the
 *  phone dropped the app: Android sends the key here (PlayerService registers it with setMediaButtonReceiver), and
 *  the show carries on from where it stopped. When the player is running, its MediaSession takes the keys itself. */
public class MediaButton extends BroadcastReceiver {
    @Override public void onReceive(Context c, Intent i) {
        android.view.KeyEvent k = i.getParcelableExtra(Intent.EXTRA_KEY_EVENT);
        if (k == null || k.getAction() != android.view.KeyEvent.ACTION_DOWN) return;
        int code = k.getKeyCode();
        if (code != android.view.KeyEvent.KEYCODE_MEDIA_PLAY && code != android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE) return;
        PlayerService.log("button: play while stopped (Bluetooth) -> resume");
        c.startForegroundService(new Intent(c, PlayerService.class).setAction(PlayerService.RESUME));
    }
}
