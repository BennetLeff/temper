#!/bin/sh
# Replay the model, route and exported design checks without touching a board.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?Path to a completed board build with geom and pins}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LC_ALL=C
cd "$tmp"
for tool in verify placement edges route; do
    rustc --edition 2021 -Dwarnings -O "$here/$tool.rs" -o "$tool"
done
node "$here/history.cjs"
./edges >edges.txt
cmp "$here/edges.txt" edges.txt
mkdir check
cd check
cp "$src/geom" "$src/pins" .
../placement
../route >route.tsv
cmp route.tsv "$here/route.tsv"
../verify
sh "$here/negative.sh"
(cd "$src" && shasum -a256 --quiet -c "$here/board.sha256")
