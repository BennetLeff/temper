#!/bin/sh
# Run from the U275 equal-area export directory.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
shasum -a256 --quiet -c "$here/inputs.sha256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Reuse the pinned Gerber decoder and continuous projection proof verbatim.
sed '/^fn evaluate(/,/^fn read(/{ /^fn read(/!d; }; /^fn main()/,$d' \
    "$here/../scallop/verify.rs" >"$tmp/combined.rs"
cat "$here/round.rs" >>"$tmp/combined.rs"
rustc --edition 2021 -O -Dwarnings --test "$tmp/combined.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -O -Dwarnings "$tmp/combined.rs" -o "$tmp/measure"
"$tmp/measure" >"$tmp/results"
cat "$here/limits.tsv" "$here/openings.tsv" "$here/allowances.tsv" | cmp - "$tmp/results"
echo 'U283 verified equal-area rounding, web limits and transfer geometry.'
