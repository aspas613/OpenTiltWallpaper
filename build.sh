#!/bin/bash
set -eu
cd "$(dirname "$0")"
home="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
bt="${BUILD_TOOLS:-$home/build-tools/35.0.0}"
sdk="${ANDROID_JAR:-$home/platforms/android-36/android.jar}"
[[ -x "$bt/aapt2" && -f "$sdk" ]] || { echo "Set ANDROID_HOME or BUILD_TOOLS + ANDROID_JAR" >&2; exit 1; }
[[ -f app/assets/elev.bin && -f app/res/drawable-nodpi/thumbnail.png ]] || { echo "Run python prepare.py demo first" >&2; exit 1; }
mkdir -p build
o=$(mktemp -d "$PWD/build/temp-XXXXXX")
trap 'rm -rf "$o"' EXIT
mkdir "$o/classes" "$o/dex"
"$bt/aapt2" compile --dir app/res -o "$o/res.zip"
"$bt/aapt2" link --java "$o" -I "$sdk" --manifest app/AndroidManifest.xml -A app/assets -o "$o/base.apk" "$o/res.zip"
java -XX:TieredStopAtLevel=1 -m jdk.compiler/com.sun.tools.javac.Main -encoding UTF-8 -source 8 -target 8 -bootclasspath "$sdk:$bt/core-lambda-stubs.jar" -d "$o/classes" app/src/*.java "$o/org/opentilt/wallpaper/R.java"
JAVA_TOOL_OPTIONS="-XX:TieredStopAtLevel=1" "$bt/d8" --release --min-api 26 --lib "$sdk" --output "$o/dex" "$o"/classes/org/opentilt/wallpaper/*.class
(cd "$o"; zip -q -j base.apk dex/classes.dex)
"$bt/zipalign" -f 4 "$o/base.apk" build/unsigned.apk
cp -r "$o/classes" build/
# Local debug signing only. Never reuse this key for public releases.
key=build/debug.jks
if [[ ! -f "$key" ]]; then
  keytool -genkeypair -keystore "$key" -alias debug -storepass android -keypass android \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug" -noprompt
fi
"$bt/apksigner" sign --ks "$key" --ks-pass pass:android --out build/OpenTilt-debug.apk build/unsigned.apk
"$bt/apksigner" verify build/OpenTilt-debug.apk
echo "Created build/OpenTilt-debug.apk"
