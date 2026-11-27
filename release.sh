#!/bin/bash
# Publish a release the app can update itself from.
#   1. bump version.txt ("<versionCode> <versionName>", the code must go up)   2. write the notes in release-notes.md
#   3. bash release.sh
# Builds and signs the APK, then creates the GitHub release v<name> with the asset AtomsMotionVoid-<code>.apk,
# which is the name the app's updater looks for (src/java/.../Updater.java).
set -e
cd "$(dirname "$0")"
read CODE NAME < version.txt
(cd research && python make_portraits.py && python wiki.py && python bundle_wiki.py && python make_web.py)   # portraits, the wiki data, the wiki inside the app (also checks its script parses), then the web version (docs/)
bash build.sh
cp AtomsMotionVoid.apk "out/AtomsMotionVoid-$CODE.apk"
gh release create "v$NAME" "out/AtomsMotionVoid-$CODE.apk" --repo Andro-Meta/atoms-motion-void --title "Version $NAME" --notes-file release-notes.md
