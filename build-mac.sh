#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(uname -sm) == 'Darwin arm64' ]] || { echo 'Build on Apple Silicon.'; exit 1; }
version=$(cat VERSION)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo 'Invalid VERSION'; exit 1; }
python3 -m venv .venv
source .venv/bin/activate
python -m pip install 'pyinstaller==6.22.3' 'pyobjc-framework-Cocoa==12.2.1' 'pyobjc-framework-ServiceManagement==12.2.1' certifi
python -m unittest -v
python -m PyInstaller --clean --noconfirm --windowed --onedir --name GoblinQuant \
  --osx-bundle-identifier com.goblinquant.desktop --target-architecture arm64 \
  --collect-data certifi --add-data 'VERSION:.' --add-data 'ui:ui' mac_app.py
app=dist/GoblinQuant.app
plist="$app/Contents/Info.plist"
plutil -replace LSUIElement -bool true "$plist"
plutil -replace CFBundleShortVersionString -string "$version" "$plist"
plutil -replace CFBundleVersion -string "$version" "$plist"
plutil -replace LSMinimumSystemVersion -string 13.0 "$plist"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
marker=$(mktemp)
trap 'rm -f "$marker"' EXIT
"$app/Contents/MacOS/GoblinQuant" --smoke-test "$marker"
grep -q ok "$marker"
ditto -c -k --keepParent "$app" dist/GoblinQuant-arm64.zip
