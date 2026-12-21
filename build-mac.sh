#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "$(uname -sm)" in
  'Darwin arm64') arch=arm64 ;;
  'Darwin x86_64') arch=universal2 ;;
  *) echo 'Build on macOS.'; exit 1 ;;
esac
version=$(cat VERSION)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo 'Invalid VERSION'; exit 1; }
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
  probe=$(mktemp -d)/GoblinQuant.app
  mkdir -p "$probe/Contents/MacOS"
  plutil -create xml1 "$probe/Contents/Info.plist"
  plutil -insert CFBundleExecutable -string GoblinQuant "$probe/Contents/Info.plist"
  plutil -insert CFBundleIdentifier -string com.goblinquant.desktop "$probe/Contents/Info.plist"
  plutil -insert CFBundlePackageType -string APPL "$probe/Contents/Info.plist"
  echo 'int main(void){return 0;}' | clang -x c - -o "$probe/Contents/MacOS/GoblinQuant"
  bash sign-mac.sh test "$probe"
fi
python3 -m venv .venv
source .venv/bin/activate
python -m pip install 'pyinstaller==6.22.3' 'pyobjc-framework-Cocoa==12.2.1' 'pyobjc-framework-ServiceManagement==12.2.1' certifi
mkdir -p build
clang -Wall -Werror -mmacosx-version-min=13.0 -arch x86_64 -arch arm64 swap.c -o build/gq-swap
python -m unittest -v
# Test the packaged addon against Lua 5.1 without bundling the test runtime.
python -m pip install --target build/lua-test --upgrade "lupa==2.6"
PYTHONPATH=build/lua-test python verify_addon.py
if command -v node >/dev/null 2>&1; then
  node --check ui/app.js
  node --check ui/lab.js
  node --test test_windows.js test_navigation.js
fi
python -m PyInstaller --clean --noconfirm --windowed --onedir --name GoblinQuant \
  --osx-bundle-identifier com.goblinquant.desktop --target-architecture "$arch" \
  --add-binary 'build/gq-swap:.' --add-data 'relaunch.sh:.' --collect-data certifi --add-data 'VERSION:.' --add-data 'ui:ui' mac_app.py
app=dist/GoblinQuant.app
plist="$app/Contents/Info.plist"
plutil -replace LSUIElement -bool true "$plist"
plutil -replace CFBundleShortVersionString -string "$version" "$plist"
plutil -replace CFBundleVersion -string "$version" "$plist"
plutil -replace LSMinimumSystemVersion -string 13.0 "$plist"
# Require a native M1 slice in every bundled executable and shared library.
while IFS= read -r -d '' binary; do
  if file -b "$binary" | grep 'Mach-O' >/dev/null; then
    lipo "$binary" -verify_arch arm64
  fi
done < <(find "$app/Contents" -type f -print0)
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
marker=$(mktemp)
trap 'rm -f "$marker"' EXIT
"$app/Contents/MacOS/GoblinQuant" --smoke-test "$marker"
grep -q ok "$marker"
ditto -c -k --keepParent "$app" dist/GoblinQuant-arm64.zip
python verify_mac_update.py
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
  # Test with a disposable identity only after packaging the ad-hoc release input.
  bash sign-mac.sh test "$app"
  # Exercise the certificate-pinned updater without uploading this test identity.
  ditto -c -k --keepParent "$app" build/signed-test.zip
  python verify_mac_update.py build/signed-test.zip
fi
