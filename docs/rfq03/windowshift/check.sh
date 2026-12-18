#!/bin/sh
# Run from a U254/U262 plot folder. Optional argument checks the exact grid.
set -eu
export LC_ALL=C
test "$#" -le 1
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
shasum -a256 --quiet -c "$here/../windowmargin/plots.sha256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed -e '1d' -e 's/use std::{env, fs};/use std::fs;/' -e '/^fn main()/,$d' "$here/../windowfit/bounds.rs" >"$tmp/reader.rs"
sed -e '/^    \/\/ For a fixed width/,$d' "$here/../windowmargin/solve.rs" >"$tmp/all.rs"
{
    echo '}'
    sed -n '/^fn predicted(/,/^fn main()/{ /^fn main()/!p; }' "$here/../windowmargin/solve.rs"
    cat "$here/solve.rs"
} >>"$tmp/all.rs"
rustc --edition 2021 -O -Dwarnings --test "$tmp/all.rs" -o "$tmp/test"
"$tmp/test"
rustc --edition 2021 -O -Dwarnings "$tmp/all.rs" -o "$tmp/run"
"$tmp/run" "$@" >"$tmp/output.tsv"
cmp "$tmp/output.tsv" "$here/bounds.tsv"
if test "$#" = 1;then
    echo 'U269 matched the retained U254 export including every hole.'
fi
echo 'U269 verified shifted U4 rectangle bounds and exact-area infeasibility.'
