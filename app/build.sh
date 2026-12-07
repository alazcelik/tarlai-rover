#!/usr/bin/env bash
# =====================================================================================
#  tarlAI app - build everything in one go
#
#    ./build.sh            -> app/dist/tarlAI.apk           (Android phone app)
#                             app/dist/tarlAI-Studio.html   (computer app, one file)
#                             app/dist/tarlAI-phone.html    (phone app as one file, to try in a browser)
#    ./build.sh html       -> only the two .html files (no Android SDK needed)
#
#  The APK is built with the Android SDK tools directly (aapt2, javac, d8, apksigner),
#  NOT with Gradle. Why: Gradle downloads ~200 MB of plugins from the internet on the first
#  run, which is slow and sometimes blocked. These tools are already inside the SDK.
#  (Android Studio users can still open app/android and press Run - see README.md.)
#
#  What you need for the APK:
#    - Java (JDK 17 or newer):         java -version
#    - Android SDK with "platforms;android-34" and "build-tools;34.0.0".
#      Tell this script where the SDK is with ANDROID_HOME, e.g.
#        ANDROID_HOME=~/Android/Sdk ./build.sh
#  What you need for the .html files: only Python 3.
# =====================================================================================

# Stop at the first error, treat unset variables as errors, and fail if any part of a pipe fails.
set -euo pipefail

# ---- where things are ---------------------------------------------------------------
APP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"   # the app/ folder, wherever you run this from
WEB="$APP/web"                     # the source files you edit
WEB_BUILD="$APP/web-build"         # a cleaned copy that goes into the APK (made fresh every time)
ANDROID="$APP/android/app/src/main"
DIST="$APP/dist"                   # finished files end up here
TMP="$APP/android/build/nogradle"  # scratch space for the APK steps (ignored by git)

ONLY_HTML=no
[ "${1:-}" = "html" ] && ONLY_HTML=yes

mkdir -p "$DIST"

# ---- 1. copy app/web -> app/web-build ------------------------------------------------
# We leave out test files and editor junk, so they don't end up inside the phone app.
echo "1/3  Copying web files to web-build/ ..."
rm -rf "$WEB_BUILD"
mkdir -p "$WEB_BUILD"
cp -R "$WEB/." "$WEB_BUILD/"
# Now delete what shouldn't ship: test folders, test files, hidden files (.DS_Store, .git...), editor backups.
find "$WEB_BUILD" -depth \( -type d \( -name test -o -name tests -o -name __tests__ \) \) -exec rm -rf {} +
find "$WEB_BUILD" -type f \( -name '*.test.js' -o -name '*.spec.js' -o -name '*_test.*' -o -name 'test_*' \
    -o -name 'test-*' -o -name '.*' -o -name '*.map' -o -name '*~' \) -delete
echo "     $(find "$WEB_BUILD" -type f | wc -l) files copied"

# ---- 2. one-file HTML versions -------------------------------------------------------
echo "2/3  Making the one-file HTML versions ..."
if [ -f "$WEB_BUILD/studio.html" ]; then
    python3 "$APP/tools/bundle.py" "$WEB_BUILD/studio.html" "$DIST/tarlAI-Studio.html"
else
    echo "     (no studio.html yet - skipped)"
fi
if [ -f "$WEB_BUILD/index.html" ]; then
    python3 "$APP/tools/bundle.py" "$WEB_BUILD/index.html" "$DIST/tarlAI-phone.html"
else
    echo "     (no index.html yet - skipped)"
fi

if [ "$ONLY_HTML" = yes ]; then
    echo "Done (HTML only)."
    exit 0
fi

# ---- 3. the Android APK --------------------------------------------------------------
echo "3/3  Building the Android APK ..."

# Find the SDK: ANDROID_HOME, ANDROID_SDK_ROOT, or the sdk.dir line Android Studio writes.
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
if [ -z "$SDK" ] && [ -f "$APP/android/local.properties" ]; then
    SDK="$(sed -n 's/^sdk\.dir=//p' "$APP/android/local.properties")"
fi
if [ -z "$SDK" ] || [ ! -d "$SDK" ]; then
    echo "ERROR: Android SDK not found. Run again like this:  ANDROID_HOME=/path/to/Android/Sdk ./build.sh"
    echo "       (or './build.sh html' to only make the HTML files)"
    exit 1
fi
BT="$SDK/build-tools/34.0.0"
ANDROID_JAR="$SDK/platforms/android-34/android.jar"
for f in "$BT/aapt2" "$BT/d8" "$BT/core-lambda-stubs.jar" "$BT/zipalign" "$BT/apksigner" "$ANDROID_JAR"; do
    [ -e "$f" ] || { echo "ERROR: missing $f (install build-tools;34.0.0 and platforms;android-34)"; exit 1; }
done

# Version number: read it from app/android/app/build.gradle so there is only one place to change it.
GRADLE_FILE="$APP/android/app/build.gradle"
VERSION_CODE="$(sed -n 's/^[[:space:]]*versionCode[[:space:]]*\([0-9]*\).*/\1/p' "$GRADLE_FILE")"
VERSION_NAME="$(sed -n 's/^[[:space:]]*versionName[[:space:]]*"\([^"]*\)".*/\1/p' "$GRADLE_FILE")"
PACKAGE="com.tarlai.app"
echo "     version $VERSION_NAME (code $VERSION_CODE)"

rm -rf "$TMP"
mkdir -p "$TMP/classes" "$TMP/dex" "$TMP/gen"

# 3a. Resources (icon, colours, theme): aapt2 "compiles" each file, then "links" them into a
#     first APK together with the manifest and the web files (which go in as assets/).
#     The manifest has no package="" (Gradle adds it from 'namespace'), so we add it to a copy.
sed "s|<manifest |<manifest package=\"$PACKAGE\" |" "$ANDROID/AndroidManifest.xml" > "$TMP/AndroidManifest.xml"
"$BT/aapt2" compile --dir "$ANDROID/res" -o "$TMP/res.zip"
"$BT/aapt2" link -o "$TMP/base.apk" \
    -I "$ANDROID_JAR" \
    --manifest "$TMP/AndroidManifest.xml" \
    -R "$TMP/res.zip" \
    -A "$WEB_BUILD" \
    --min-sdk-version 26 --target-sdk-version 34 \
    --version-code "$VERSION_CODE" --version-name "$VERSION_NAME" \
    --java "$TMP/gen" \
    --auto-add-overlay

# 3b. Java -> .class files. -source/-target 8 with android.jar as the "boot" library means we
#     compile against Android's Java classes, not the computer's. (-Xlint:-options hides a
#     harmless "Java 8 is old" warning.) core-lambda-stubs.jar lets the code use  x -> ...  lambdas;
#     d8 turns them into plain classes that every Android version understands.
#     -parameters is needed because d8 34.0.0 crashes on inner classes compiled without it by Java 21.
find "$ANDROID/java" "$TMP/gen" -name '*.java' > "$TMP/sources.txt"
javac -source 8 -target 8 -parameters -Xlint:-options -encoding UTF-8 \
    -bootclasspath "$ANDROID_JAR" -classpath "$BT/core-lambda-stubs.jar" \
    -d "$TMP/classes" @"$TMP/sources.txt"

# 3c. .class files -> classes.dex (the format Android runs).
"$BT/d8" --release --min-api 26 --lib "$ANDROID_JAR" --output "$TMP/dex" $(find "$TMP/classes" -name '*.class')

# 3d. Put classes.dex into the APK (it is just a zip file).
cp "$TMP/base.apk" "$TMP/unsigned.apk"
( cd "$TMP/dex" && zip -q -X "$TMP/unsigned.apk" classes.dex )

# 3e. zipalign: lines files up on 4-byte boundaries so Android can read them without copying.
"$BT/zipalign" -p -f 4 "$TMP/unsigned.apk" "$TMP/aligned.apk"

# 3f. Sign it. Android refuses to install unsigned apps. We use the normal Android "debug key"
#     in ~/.android/debug.keystore (the same one Android Studio uses), and create it if missing.
#     It lives in your home folder, NOT in the project, so no key ever ends up in git.
KEYSTORE="$HOME/.android/debug.keystore"
if [ ! -f "$KEYSTORE" ]; then
    echo "     creating debug key $KEYSTORE"
    mkdir -p "$HOME/.android"
    keytool -genkeypair -keystore "$KEYSTORE" -storepass android -keypass android \
        -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
        -dname "CN=Android Debug,O=Android,C=US" >/dev/null 2>&1
fi
"$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:android --key-pass pass:android \
    --ks-key-alias androiddebugkey --out "$DIST/tarlAI.apk" "$TMP/aligned.apk"
rm -f "$DIST/tarlAI.apk.idsig"   # a side file only needed for "incremental install"; not useful here

# 3g. Check the result, so a broken APK is caught here and not on the phone.
"$BT/apksigner" verify "$DIST/tarlAI.apk"
unzip -l "$DIST/tarlAI.apk" | grep -q ' assets/index.html$' \
    || echo "     warning: assets/index.html is not in the APK (app/web/index.html missing?)"

echo
echo "Done:"
ls -lh "$DIST" | sed -n '2,$p' | awk '{print "     " $5 "\t" $9}'
echo "Install on a phone: see README.md (copy tarlAI.apk to the phone, or: adb install -r dist/tarlAI.apk)"
