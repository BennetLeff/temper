#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
(cd "$root"; shasum -a256 --quiet -c "$here/../originals.sha256")
cd "$here"
shasum -a256 --quiet -c results.sha256
(cd ../edgeframe; shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sh setup.sh "$root" >"$tmp/log" || { tail -16 "$tmp/log";exit 1; }
sed -n '/^variant[[:space:]]/,$p' "$tmp/log" | cmp - outcomes.tsv
cat "$tmp/log"
(cd "$root"; shasum -a256 --quiet -c "$here/../originals.sha256")
echo 'U483 verified 36 simulated binding cases and denied reuse across starts. No installed provider.'
