#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p t/com/android/tools
cat > t/com/android/tools/test_config.properties <<CONF
android_merged_manifest=../app/AndroidManifest.xml
android_merged_assets=../app/assets
android_merged_resources=../app/res
android_resource_apk=../build/unsigned.apk
android_custom_package=org.opentilt.wallpaper
CONF
cp="t:$(echo lib/*.jar | tr " " ":"):../build/classes"
java -m jdk.compiler/com.sun.tools.javac.Main -proc:none -cp "$cp" -d t Verify.java
java --add-opens=java.base/java.io=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED --add-opens=java.base/java.nio=ALL-UNNAMED -XX:TieredStopAtLevel=1 -Xmx1800m -Djava.awt.headless=true -Drobolectric.usePreinstrumentedJars=false -Drobolectric.offline=true -Drobolectric.dependency.dir="$PWD/lib" -cp "$cp" org.junit.runner.JUnitCore org.opentilt.wallpaper.Verify
