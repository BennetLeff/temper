#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$here/../expiry";shasum -a256 --quiet -c results.sha256)
log=$(mktemp)
trap 'rm -f "$log"' EXIT
sh "$here/verify.sh" "$1" >"$log" || { tail -20 "$log";exit 1; }
cat "$log"
tail -5 "$log" | head -4 | cmp - "$here/images.sha256"
