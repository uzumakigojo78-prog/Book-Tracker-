#!/usr/bin/env bash
# Builds build/Mono.apk. Works on Ubuntu, including WSL on Windows. One-time setup:
#   sudo apt install aapt apksigner zipalign dalvik-exchange libandroid-23-java \
#        openjdk-21-jdk-headless maven git python3-numpy python3-pil
# KEYSTORE / KEYSTORE_PASS choose the signing key; a new one is made if it's missing.
# Keep that key: Android only installs an update signed with the same one.
set -euo pipefail
cd "$(dirname "$0")"

LAWNICONS_COMMIT=${LAWNICONS_COMMIT:-626f440f683f201514452330de1f3918caaf22fa}
SDK=/usr/lib/android-sdk/platforms/android-23/android.jar
API=org.robolectric:android-all:15-robolectric-12650502
API_JAR=${API_JAR:-$HOME/.m2/repository/org/robolectric/android-all/${API##*:}/android-all-${API##*:}.jar}
KEYSTORE=${KEYSTORE:-$PWD/mono.keystore}
export KEYSTORE_PASS=${KEYSTORE_PASS:-monomono}

rm -rf build/gen build/work && mkdir -p build/gen/res build/work/classes build/work/java

if [ ! -d build/lawnicons ]; then
  git init -q build/lawnicons
  git -C build/lawnicons fetch -q --depth 1 https://github.com/LawnchairLauncher/lawnicons "$LAWNICONS_COMMIT"
  git -C build/lawnicons checkout -q FETCH_HEAD
fi
[ -f "$API_JAR" ] || mvn -q dependency:get -Dartifact="$API" -Dtransitive=false

python3 tools/make_wallpapers.py build/gen/res/drawable-nodpi & walls=$!
python3 tools/convert_icons.py build/lawnicons build/gen
wait $walls
python3 - <<'PY'
from PIL import Image, ImageDraw
img = Image.new("RGBA", (768, 768))
ImageDraw.Draw(img).ellipse([0, 0, 767, 767], fill="black")
img.resize((192, 192), Image.LANCZOS).save("build/gen/res/drawable-nodpi/icon_back.png")
PY
cp build/lawnicons/LICENSE build/gen/assets/LICENSE-lawnicons.txt

aapt package -f -0 arsc -M app/AndroidManifest.xml -S app/res -S build/gen/res --auto-add-overlay \
  -A build/gen/assets -I "$SDK" -J build/work/java -F build/work/unsigned.apk
javac -nowarn -Xlint:-options --release 8 -cp "$API_JAR" -d build/work/classes \
  $(find app/java build/work/java -name '*.java')
dalvik-exchange --dex --min-sdk-version=26 --output=build/work/classes.dex build/work/classes
(cd build/work && aapt add unsigned.apk classes.dex >/dev/null)
zipalign -f -p 4 build/work/unsigned.apk build/work/aligned.apk

[ -f "$KEYSTORE" ] || keytool -genkeypair -keystore "$KEYSTORE" -storepass:env KEYSTORE_PASS \
  -alias mono -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Mono Icon Pack"
apksigner sign --ks "$KEYSTORE" --ks-pass env:KEYSTORE_PASS --out build/Mono.apk build/work/aligned.apk
apksigner verify --min-sdk-version 26 build/Mono.apk
ls -lh build/Mono.apk
