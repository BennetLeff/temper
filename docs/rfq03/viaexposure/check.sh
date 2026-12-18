#!/bin/sh
# Arguments are the U280 and retained front-drill geometry tables, respectively.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "${1:?U280 geometry}" "$tmp/before.tsv"
cp "${2:?22-via geometry}" "$tmp/after.tsv"
cp "$here/../frontdrill/moves.tsv" "$tmp/"
cd "$tmp"
shasum -a256 --quiet -c "$here/boards.sha256"
# Keep the earlier capsule clipping, network lists, parser and tests.
sed '/^fn main()/,/^}/d' "$here/../clock/sweep.rs" >combined.rs
cat "$here/risk.rs" >>combined.rs
rustc --edition 2021 -O -Dwarnings --test combined.rs -o tests
./tests
rustc --edition 2021 -O -Dwarnings combined.rs -o run
./run >actual
cmp actual "$here/pairs.tsv"
awk 'NR>1 {n++; if ($11>$10) exit 1} END{if(n!=98) exit 1}' actual
echo 'U293 verified 22 via neighborhoods and both changed traces per via.'
