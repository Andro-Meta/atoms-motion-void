# Atoms, Motion & the Void (fan app)

An unofficial Android app for Sean Hurley's podcast *Atoms, Motion & the Void*, with a built-in fan wiki
("The Sherwin Sleeves Notebooks").

- **Every episode streams from the official sources**: the podcast feed first, atomsmotion.com second. The app holds no
  audio of its own, so every listen counts for the show.
- **Scripts** follow along with the audio; tap a line to jump there.
- **The wiki** works offline: characters, places, stories, an atlas of six maps, Sherwin-isms, and a spoiler-safe
  "Story so far" that only shows what you've already heard.
- **Sleep mode** can skip or soften the songs and even out the volume.

## Install

Download the latest `AtomsMotionVoid-<n>.apk` from [Releases](https://github.com/Andro-Meta/atoms-motion-void/releases/latest)
and open it on your phone (Android 8 or newer). After that, the app tells you when there's an update; tap Update, it downloads, then tap Install and
the file in Downloads, and Android asks you to confirm; tap **Version · Check for updates** at the bottom of the episode list to check by hand
(long-press it to turn automatic checks off).

## Build

No Gradle: `bash build.sh` uses the Android SDK build tools directly (see the paths at the top of the script).
`research/` holds the scripts that build the wiki (`wiki.py`, `bundle_wiki.py`, `explore_data.py`) and the data behind it.
Releases: bump `version.txt`, write `release-notes.md`, run `bash release.sh`.

This is a fan project, not affiliated with the show. All episodes and the world of Lemon belong to Sean Hurley.
