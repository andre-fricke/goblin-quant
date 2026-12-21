#!/bin/bash
# Called only on an isolated macOS runner. Never install a trusted root.
set -euo pipefail
umask 077
mode=$1
app=$2
work=$(mktemp -d)
chain="$work/signing.keychain-db"
original=()
while IFS= read -r entry; do
  [[ -n "$entry" ]] && original+=("$entry")
done < <(security list-keychains -d user | sed -E 's/^[[:space:]]*"//;s/"$//')
cleanup() {
  if (( ${#original[@]} )); then security list-keychains -d user -s "${original[@]}" || true; fi
  security delete-keychain "$chain" >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT
case "$mode" in
  test) GQ_MAC_IDENTITY=$(bash signing-identity.sh test) ;;
  release)
    : "${GQ_MAC_IDENTITY:?Signing identity missing. Refusing ad-hoc release.}"
    ;;
  *) exit 2 ;;
esac
bundle_pass=${GQ_MAC_IDENTITY%%:*}
[[ "$bundle_pass" =~ ^[0-9a-f]{64}$ ]]
printf '%s' "${GQ_MAC_IDENTITY#*:}" | /usr/bin/base64 -D >"$work/identity.p12"
unset GQ_MAC_IDENTITY
password=$(openssl rand -hex 32)
security create-keychain -p "$password" "$chain"
security list-keychains -d user -s "$chain" "${original[@]}"
security set-keychain-settings -lut 600 "$chain"
security unlock-keychain -p "$password" "$chain"
security import "$work/identity.p12" -k "$chain" -P "$bundle_pass" -T /usr/bin/codesign
unset bundle_pass
rm "$work/identity.p12"
echo "Configuring temporary signing key access"
security set-key-partition-list -S apple-tool:,apple: -s -k "$password" "$chain" >/dev/null
unset password
# The hash is the public certificate identifier used by Apple's requirement language.
security find-identity -p codesigning "$chain"
leaf=$(security find-certificate -c "GoblinQuant" -Z "$chain" | awk '/^SHA-1 hash:/{print $3}')
[[ "$leaf" =~ ^[0-9A-Fa-f]{40}$ ]]
rule="identifier \"com.goblinquant.desktop\" and certificate leaf = H\"$leaf\""
sign_app() {
  echo "Signing app with certificate $leaf"
  codesign --force --keychain "$chain" --sign "$leaf" --timestamp=none -r="designated => $rule" "$app"
  echo "Checking designated requirement"
  codesign --verify --deep --strict --all-architectures -R="$rule" "$app"
}
plutil -replace GQSigningCertificate -string "$leaf" "$app/Contents/Info.plist"
sign_app
if [[ "$mode" == test ]]; then
  # Different signed resources, same designated requirement, as on a subsequent release.
  before=$(codesign -d -r- "$app" 2>&1 | grep '^designated => ')
  plutil -replace GQTestRevision -integer 2 "$app/Contents/Info.plist"
  sign_app
  after=$(codesign -d -r- "$app" 2>&1 | grep '^designated => ')
  [[ "$before" == "$after" ]]
  echo "Two revisions matched the same certificate and designated requirement."
fi
