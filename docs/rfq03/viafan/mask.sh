#!/bin/sh
# Arguments are the combined plots and the exact proposed coordinates.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
out=$3
cp "$1/rim.art" "$2" "$here/mask.rs" "$tmp/"
cd "$tmp"
sed '1,2d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >shapes.rs
rustc --edition 2021 --test -Dwarnings mask.rs -o tests
./tests >&2
rustc --edition 2021 -O -Dwarnings mask.rs -o masks
./masks
cp grid.tsv "$out"
