#!/bin/zsh
# Build Vocal.app. The app is a thin launcher that runs this project's venv, so code
# changes apply without rebuilding. Usage: scripts/build_app.sh [destination-dir]
set -euo pipefail

ROOT="${0:A:h:h}"
DEST="${1:-/Applications}"
APP="$DEST/Vocal.app"
PY="$ROOT/.venv/bin/python"

[[ -x "$PY" ]] || { echo "Missing $PY. Run: uv venv --python 3.12 && uv pip install -e ." >&2; exit 1; }

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Vocal</string>
  <key>CFBundleDisplayName</key><string>Vocal</string>
  <key>CFBundleIdentifier</key><string>com.dwoodard.vocal</string>
  <key>CFBundleExecutable</key><string>Vocal</string>
  <key>CFBundleIconFile</key><string>Vocal</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleVersion</key><string>0.1.0</string>
  <key>LSUIElement</key><true/>
</dict></plist>
PLIST

cat > "$APP/Contents/MacOS/Vocal" <<LAUNCH
#!/bin/zsh
cd "$ROOT"
"$PY" -m vocal.app >> "\$HOME/Library/Logs/Vocal.log" 2>&1
LAUNCH
chmod +x "$APP/Contents/MacOS/Vocal"

ICONSET="$(mktemp -d)/Vocal.iconset"
mkdir -p "$ICONSET"
"$PY" "$ROOT/scripts/make_icon.py" "$ICONSET/base.png"
for s in 16 32 128 256 512; do
  sips -z $s $s "$ICONSET/base.png" --out "$ICONSET/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$ICONSET/base.png" --out "$ICONSET/icon_${s}x${s}@2x.png" >/dev/null
done
rm "$ICONSET/base.png"
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/Vocal.icns"

echo "Built $APP"
