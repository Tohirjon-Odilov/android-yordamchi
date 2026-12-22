#!/bin/bash
# APK'lar va Mac ilovasini qayta yig'adi. Oddiy foydalanish uchun kerak emas.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(cd .. && pwd)
SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
BT="$SDK/build-tools/35.0.0"
JAR="$SDK/platforms/android-35/android.jar"
KEY="$PWD/kalit.jks"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

[ -f "$KEY" ] || keytool -genkeypair -keystore "$KEY" -storepass yordamchi -keypass yordamchi -alias y \
  -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Yordamchi" 2>/dev/null

mkdir -p "$ROOT/dastur/apk"
for app in ekran mikrofon; do
  out="$WORK/$app"; mkdir -p "$out/classes"
  res=()
  if [ -d "$app/res" ]; then "$BT/aapt2" compile --dir "$app/res" -o "$out/res.zip"; res=("$out/res.zip"); fi
  "$BT/aapt2" link -I "$JAR" --manifest "$app/AndroidManifest.xml" -o "$out/base.apk" ${res[@]+"${res[@]}"}
  javac -nowarn -source 8 -target 8 -bootclasspath "$JAR:$BT/core-lambda-stubs.jar" -d "$out/classes" $(find "$app/src" -name '*.java') 2>&1 | grep -v '^warning\|^[0-9]* warning\|^Note' || true
  "$BT/d8" --release --min-api 21 --lib "$JAR" --output "$out" $(find "$out/classes" -name '*.class')
  (cd "$out" && zip -q base.apk classes.dex)
  "$BT/zipalign" -f 4 "$out/base.apk" "$out/aligned.apk"
  "$BT/apksigner" sign --ks "$KEY" --ks-pass pass:yordamchi --min-sdk-version 21 --out "$ROOT/dastur/apk/$app.apk" "$out/aligned.apk"
  rm -f "$ROOT/dastur/apk/$app.apk.idsig"
done

# Ikki marta bosib ochiladigan Mac ilovasi
APP="$ROOT/Android Yordamchi.app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp -R "$ROOT/dastur" "$APP/Contents/Resources/dastur"
rm -rf "$APP/Contents/Resources/dastur/__pycache__"
cat > "$APP/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Android Yordamchi</string>
<key>CFBundleIdentifier</key><string>uz.yordamchi.mac</string>
<key>CFBundleExecutable</key><string>ochish</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSUIElement</key><true/>
<key>NSLocalNetworkUsageDescription</key><string>TV qutini uy Wi-Fi tarmog'idan topish va unga ulanish uchun.</string>
<key>LSArchitecturePriority</key><array><string>arm64</string><string>x86_64</string></array>
</dict></plist>
EOF
cat > "$APP/Contents/MacOS/ochish" <<'EOF'
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
if ! /usr/bin/python3 -c 1 2>/dev/null; then
  osascript -e 'display alert "Python kerak" message "Hozir chiqqan oynada O‘rnatish (Install) tugmasini bosing. Tugagach, Android Yordamchi dasturini qayta oching."'
  exit 1
fi
exec /usr/bin/python3 "$(cd "$(dirname "$0")/../Resources/dastur" && pwd)/server.py"
EOF
chmod +x "$APP/Contents/MacOS/ochish"
codesign --force -s - "$APP" 2>/dev/null
# Tarqatish uchun bitta ZIP (kalit va manba kodisiz)
rm -f "$ROOT/Android-Yordamchi.zip"
(cd "$ROOT" && zip -qry Android-Yordamchi.zip "Android Yordamchi.app" "Windows uchun.bat" "Linux uchun.sh" dastur -x '*__pycache__*' '*.DS_Store')
ls -la "$ROOT/dastur/apk"
echo "Tayyor: $APP"
