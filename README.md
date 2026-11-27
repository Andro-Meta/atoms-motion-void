# Atoms, Motion & the Void (fan app)

An unofficial Android app for Sean Hurley's podcast *Atoms, Motion & the Void*, with a built-in fan wiki,
"The Sherwin Sleeves Notebooks". It covers all 83 shows: the 60 episodes, the specials, the Old Numbers and the
*Unputdownable* serial.

<p align="center">
  <img src="docs/screens/listen.jpg" width="19%" alt="The Listen tab">
  <img src="docs/screens/read-along.jpg" width="19%" alt="The player with the read-along card">
  <img src="docs/screens/story-so-far.jpg" width="19%" alt="A story page with Story so far">
  <img src="docs/screens/wander.jpg" width="19%" alt="Wander: a random page">
  <img src="docs/screens/atlas.jpg" width="19%" alt="The atlas of Lemon">
</p>

## Listen

- **Every episode streams from the official sources**: the podcast feed first, atomsmotion.com second. The app holds no
  audio of its own, so every listen counts for the show.
- **Grouped by story**: the episodes sit in their serials (Before the First Account, the First Account and the rest),
  each one folding open on where you are, with how much you've heard.
- **Continue listening / Up next** picks up where you stopped, or starts the next one.
- **Chapter markers** for the serials, and a short spoiler-free premise for every show.
- **Where was I?** Come back after a while and the app shows the last thing Sherwin said before you stopped, in his
  own words.
- **Speed, downloads for offline, and a sound menu**: skip or soften the songs and even out the volume for falling
  asleep.

## Read along

- **The read-along card** follows Sherwin word by word, the phrase he is saying lit up. Tap **Open** for the whole
  script, or tap any line to jump there. The timing is measured against the audio: each paragraph starts when its first
  words are spoken.
- **Who's here now**: the people, places and things in the scene you're hearing, one tap from their wiki page.
- **Map**: the place being described, shown on the atlas as you listen.

## The Sherwin Sleeves Notebooks

- **489 pages**, offline: characters, places, things, themes, a timeline, Sherwin-isms and an A–Z. Every claim cites
  the episode and minute, and a ▶ plays you that moment.
- **Portraits** for 151 characters.
- **Spoiler-safe**: pages show only what you've already heard. **Story so far** sums up a serial from the episodes in
  your history. Turn on Spoilers to see everything.
- **The atlas**: six maps drawn from the stories, from Lemon and Marked Mountain to the far north, with each place you've
  heard of marked. Take the tour, or wander them yourself.
- **Wander**: deals you a random page you haven't opened yet, and keeps count of how much of the Notebooks you've
  explored.

## And a few things to find

Sherwin keeps secrets, and so does the app. Some of them only turn up at the right hour, or once you've heard enough.

## In a browser

No install: open **[andro-meta.github.io/atoms-motion-void](https://andro-meta.github.io/atoms-motion-void/)** on any phone or computer. On a phone,
"Add to Home Screen" makes it open like an app. It has the player with the read-along card, your place and what you've
heard (kept in that browser), and the whole wiki. AMV 19–37 and the Old Numbers are only on atomsmotion.com, which a
secure web page can't play, so the browser version plays the Internet Archive's copy of the same files. Captain Atomic
was never archived, so it opens in its own tab.

## Install

Download the latest `AtomsMotionVoid-<n>.apk` from [Releases](https://github.com/Andro-Meta/atoms-motion-void/releases/latest)
and open it on your phone (Android 8 or newer). After that, the app tells you when there's an update: tap Update, it
downloads, then open the file in Downloads and Android asks you to confirm. Tap **Version · Check for updates** at the
bottom of the episode list to check by hand or to turn automatic checks off.

## Build

No Gradle: `bash build.sh` uses the Android SDK build tools directly (see the paths at the top of the script).
`research/` holds the scripts that build the wiki (`wiki.py`, `bundle_wiki.py`, `explore_data.py`), the read-along
scripts (`make_scripts.py`), the portraits (`make_portraits.py`) and the data behind them.
Releases: bump `version.txt`, write `release-notes.md`, run `bash release.sh`.

This is a fan project, not affiliated with the show. All episodes and the world of Lemon belong to Sean Hurley.
