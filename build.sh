#!/bin/bash
# Build "Atoms, Motion & the Void" without Gradle (same toolchain as ../curated-tube/build.sh).
# Signed with release.jks (alias amv); its password is in release.pass. Keep both: updates must be signed with the same key.
set -e
cd "$(dirname "$0")"
SDK="/c/Users/Owner/AppData/Local/Android/Sdk"; BT="$SDK/build-tools/35.0.0"; JAR="$SDK/platforms/android-34/android.jar"
JDK="/c/Program Files/Eclipse Adoptium/jdk-17.0.8.7-hotspot/bin"
read CODE NAME < version.txt   # e.g. "5 1.4": versionCode (must go up every release) and the name people see
rm -rf out; mkdir -p out/gen out/classes
"$BT/aapt2.exe" compile --dir src/res -o out/res.zip
"$BT/aapt2.exe" link -I "$JAR" --manifest src/AndroidManifest.xml out/res.zip -A assets \
    --min-sdk-version 26 --target-sdk-version 34 --version-code "$CODE" --version-name "$NAME" --java out/gen -o out/base.apk
"$JDK/javac.exe" --release 8 -encoding UTF-8 -nowarn -classpath "$JAR" -d out/classes $(find src/java out/gen -name '*.java')
"$BT/d8.bat" --lib "$JAR" --min-api 26 --release --output out $(find out/classes -name '*.class')
(cd out && python -c "
import zipfile
src = zipfile.ZipFile('base.apk')
with zipfile.ZipFile('unsigned.apk', 'w') as dst:
    for i in src.infolist(): dst.writestr(i, src.read(i.filename), compress_type=i.compress_type)
    dst.write('classes.dex', 'classes.dex', compress_type=zipfile.ZIP_DEFLATED)
")
"$BT/zipalign.exe" -f 4 out/unsigned.apk out/aligned.apk
P="$(tr -d '\r\n' < release.pass)"
"$BT/apksigner.bat" sign --ks release.jks --ks-key-alias amv --ks-pass "pass:$P" --key-pass "pass:$P" --out AtomsMotionVoid.apk out/aligned.apk
"$BT/apksigner.bat" verify AtomsMotionVoid.apk && ls -la AtomsMotionVoid.apk
