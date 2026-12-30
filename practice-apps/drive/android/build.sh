#!/bin/sh
# Builds the practice APK with the Android SDK command-line tools only (no Gradle).
# Needs ANDROID_HOME and a JDK 17 or newer on PATH (or JAVA_HOME).
set -eu
cd "$(dirname "$0")"
: "${ANDROID_HOME:?set ANDROID_HOME to your Android SDK folder}"
if [ -n "${JAVA_HOME:-}" ]; then PATH="$JAVA_HOME/bin:$PATH"; fi
TOOLS=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
PLATFORM=$(ls -d "$ANDROID_HOME"/platforms/android-* | sort -V | tail -1)/android.jar

# The debug key stays between builds, so a new build installs over the old one.
rm -rf build/classes build/gen build/*.apk build/*.zip build/classes.dex
mkdir -p build/classes build/gen
"$TOOLS/aapt2" compile --dir res -o build/res.zip
"$TOOLS/aapt2" link -o build/unsigned.apk -I "$PLATFORM" --manifest AndroidManifest.xml --java build/gen build/res.zip
javac -nowarn --release 17 -classpath "$PLATFORM" -d build/classes $(find src build/gen -name '*.java')
"$TOOLS/d8" --lib "$PLATFORM" --min-api 30 --output build $(find build/classes -name '*.class')
(cd build && zip -q unsigned.apk classes.dex)
"$TOOLS/zipalign" -f 4 build/unsigned.apk build/aligned.apk
# A throwaway debug key: the app is only ever installed on practice emulators.
[ -f build/debug.keystore ] || keytool -genkeypair -keystore build/debug.keystore -storepass android -keypass android -alias debug \
  -keyalg RSA -keysize 2048 -validity 365 -dname "CN=SkillKraft Practice" >/dev/null 2>&1
"$TOOLS/apksigner" sign --ks build/debug.keystore --ks-pass pass:android --out build/skillkraft-drive.apk build/aligned.apk
echo "Built $(pwd)/build/skillkraft-drive.apk"
