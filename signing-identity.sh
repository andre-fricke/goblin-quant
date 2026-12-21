#!/bin/bash
# Produce a single-use CI test identity or provision the stable release secret once.
set -euo pipefail
umask 077
repo=andre-fricke/goblin-quant
mode=${1:-setup}
if [[ "$mode" == setup ]]; then
  command -v gh >/dev/null || { echo "Install GitHub CLI and run gh auth login first." >&2; exit 1; }
  gh auth status --hostname github.com >/dev/null
  [[ "$(gh api "repos/$repo" --jq .permissions.admin)" == true ]]
  names=$(gh api --paginate "repos/$repo/actions/secrets?per_page=100" --jq '.secrets[].name')
  if grep -qx GQ_MAC_IDENTITY <<<"$names"; then
    echo "Signing identity already configured. No key was replaced."
    exit 0
  fi
elif [[ "$mode" != test || -t 1 ]]; then
  exit 2
fi
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cat >"$dir/cert.cnf" <<'CONF'
[req]
prompt = no
distinguished_name = subject
x509_extensions = extensions
[subject]
CN = GoblinQuant Release Signing
[extensions]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature
extendedKeyUsage = critical,codeSigning
CONF
openssl req -new -x509 -newkey rsa:3072 -nodes -days 3650 -sha256 -config "$dir/cert.cnf" \
  -keyout "$dir/key.pem" -out "$dir/cert.pem"
# PKCS#12 is only a transport envelope inside the encrypted GitHub secret.
export GQ_P12_PASS=$(openssl rand -hex 32)
openssl pkcs12 -export -in "$dir/cert.pem" -inkey "$dir/key.pem" -passout env:GQ_P12_PASS \
  -keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES -macalg sha1 -out "$dir/identity.p12"
if [[ "$mode" == test ]]; then
  printf '%s:' "$GQ_P12_PASS"
  openssl base64 -A -in "$dir/identity.p12"
else
  { printf '%s:' "$GQ_P12_PASS"; openssl base64 -A -in "$dir/identity.p12"; } | gh secret set GQ_MAC_IDENTITY --repo "$repo"
  openssl x509 -in "$dir/cert.pem" -noout -fingerprint -sha256
  gh workflow run release.yml --repo "$repo" --ref main
fi
