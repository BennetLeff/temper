#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a256 --quiet -c results.sha256
(cd ../fitjoint; shasum -a256 --quiet -c results.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
rustc --edition 2021 -Dwarnings --test -O travel.rs -o "$work/lattice"
"$work/lattice" >"$work/tests"
grep -Fq '2 passed; 0 failed' "$work/tests"
rustc --edition 2021 -Dwarnings -O travel.rs -o "$work/travel"
python3 -IB test.py "$work/travel" >"$work/actual"
cmp results.tsv "$work/actual"
cat "$work/actual"
echo 'Fixed X and yaw search verified. Only synthetic J3 envelopes checked.'
