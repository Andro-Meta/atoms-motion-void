package com.sherwinsleeves.amv;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** A few times a day (when there's internet), checks the podcast feed and says when a new show is out. */
public final class FeedCheck extends JobService {
    static final int JOB = 1;

    /** Idempotent; called on every app start. */
    static void schedule(Context c) {
        JobScheduler js = c.getSystemService(JobScheduler.class);
        if (js.getPendingJob(JOB) != null) return;
        js.schedule(new JobInfo.Builder(JOB, new ComponentName(c, FeedCheck.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setPeriodic(6 * 60 * 60 * 1000L)   // ponytail: every 6 h is plenty for a show that posts a few times a year
                .setPersisted(true)                 // survives a reboot
                .build());
    }

    @Override public boolean onStartJob(JobParameters p) {
        new Thread(() -> { check(this); jobFinished(p, false); }).start();
        return true;
    }

    @Override public boolean onStopJob(JobParameters p) { return true; }

    static void check(Context c) {
        List<Episode> eps = Episode.load(c);
        Set<String> before = new HashSet<>();
        for (Episode e : eps) before.add(e.id);
        if (!Episode.update(c, eps)) return;
        List<Episode> fresh = new ArrayList<>();
        for (Episode e : eps) if (!before.contains(e.id)) fresh.add(e);
        for (Episode e : fresh) announce(c, e);
    }

    static void announce(Context c, Episode e) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("new", "New episodes", NotificationManager.IMPORTANCE_DEFAULT));
        Intent open = new Intent(c, MainActivity.class).putExtra("episode", e.id).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        nm.notify(e.id.hashCode(), new Notification.Builder(c, "new")
                .setSmallIcon(android.R.drawable.ic_media_play)
                .setContentTitle("New from Sherwin Sleeves: " + e.label())
                .setContentText(e.desc)
                .setStyle(new Notification.BigTextStyle().bigText(e.desc))
                .setContentIntent(PendingIntent.getActivity(c, e.id.hashCode(), open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT))
                .setAutoCancel(true)
                .build());
    }
}
