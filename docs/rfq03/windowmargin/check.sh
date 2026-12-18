#!/bin/sh
# Run from the scratch plot directory with U232 center.art and center.nm.
set -eu
export LC_ALL=C
test "$#" -le 1
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
shasum -a256 --quiet -c "$here/plots.sha256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed -e '1d' -e 's/use std::{env, fs};/use std::fs;/' -e '/^fn main()/,$d' "$here/../windowfit/bounds.rs" >"$tmp/reader.rs"
cp "$here/solve.rs" "$tmp/"
rustc --edition 2021 -O -Dwarnings --test "$tmp/solve.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -O -Dwarnings "$tmp/solve.rs" -o "$tmp/run"
"$tmp/run" "$@" >"$tmp/actual"
cat "$here/grid.tsv" "$here/capacity.tsv" "$here/alternatives.tsv" | cmp - "$tmp/actual"
if test "$#" = 1;then
    echo 'U254 matched every new aperture and drill record.'
fi
echo 'U254 verified individual U4 windows and area limits.'
