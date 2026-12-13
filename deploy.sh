#!/usr/bin/env bash
# Deploy Gnome's Gold to the Onyx testnet and seed a first hunt.
#
# Prerequisites:
#   1. gno toolchain v1.8.1 on PATH (https://docs.gno.land)
#   2. The deploy key funded from https://faucet.gno.land (pick Onyx,
#      100 GNOT per claim). Deploy + seed hunt needs ~30 GNOT.
#      Address: g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc
#
# Usage:
#   ./deploy.sh              # deploy realm only
#   ./deploy.sh --seed       # deploy, then create hunt #1 and dig it
#
# Environment:
#   GNOKEY_HOME   keybase dir (default: ./.gnokey-home if present)
#   KEY_NAME      deploy key name (default: gnomesgold)
#   RPC           remote (default: https://rpc.onyx.testnets.gno.land:443;
#                 behind a CONNECT-only egress proxy, run
#                 scripts/rpc_shim.py and set RPC=http://127.0.0.1:26658)
#   PASSWORD_FILE read key password from this file instead of prompting
set -euo pipefail
cd "$(dirname "$0")"

PKG="gno.land/r/g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc/gnomesgold"
ADDR="g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc"
KEY_NAME="${KEY_NAME:-gnomesgold}"
RPC="${RPC:-https://rpc.onyx.testnets.gno.land:443}"
CHAINID="onyx-1"
HOME_FLAG=()
[ -n "${GNOKEY_HOME:-}" ] && HOME_FLAG=(-home "$GNOKEY_HOME")
[ -z "${GNOKEY_HOME:-}" ] && [ -d .gnokey-home ] && HOME_FLAG=(-home .gnokey-home)

run_gnokey() {
  if [ -n "${PASSWORD_FILE:-}" ]; then
    gnokey "$@" -insecure-password-stdin < "$PASSWORD_FILE"
  else
    gnokey "$@"
  fi
}

echo "== balance of $ADDR via $RPC =="
gnokey query "auth/accounts/$ADDR" "${HOME_FLAG[@]}" -remote "$RPC" || {
  echo "Query failed. If this is a TLS/proxy error, start scripts/rpc_shim.py"
  echo "and re-run with RPC=http://127.0.0.1:26658"
  exit 1
}

echo "== deploy realm $PKG =="
run_gnokey maketx addpkg \
  -pkgpath "$PKG" \
  -pkgdir ./realm \
  -gas-fee 5000000ugnot \
  -gas-wanted 50000000 \
  -max-deposit 20000000ugnot \
  -chainid "$CHAINID" \
  -remote "$RPC" \
  "${HOME_FLAG[@]}" \
  "$KEY_NAME"

echo "Realm page: https://onyx.testnets.gno.land/r/g1aexcsgxxs04fn7zgdve5p7xzz5kpmhlzczycjc/gnomesgold"

if [ "${1:-}" = "--seed" ]; then
  # Seed hunt #1: treasure cell 12, salt printed below — testnet demo only,
  # the salt is public on purpose so anyone can verify the reveal.
  SALT="tavern-demo-salt-1"
  COMMIT="$(python3 scripts/commitment.py 12 "$SALT")"
  echo "== seed hunt: cell 12, salt $SALT, commitment $COMMIT =="
  run_gnokey maketx call -pkgpath "$PKG" -func CreateHunt \
    -send 10000000ugnot \
    -args "Under the old oak" -args "third row, they say" \
    -args "$COMMIT" -args 1000000 -args 720 \
    -gas-fee 1000000ugnot -gas-wanted 20000000 \
    -chainid "$CHAINID" -remote "$RPC" "${HOME_FLAG[@]}" "$KEY_NAME"
  echo "Hunt created. Dig it from a second key, then CloseHunt + Reveal 12 $SALT."
fi
