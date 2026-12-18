#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$1/rim.art" "$here/bounds.rs" "$tmp/"
cd "$tmp"
sed '1,2d;/^fn inspect(/,$d;s/{BTreeMap, BTreeSet}/BTreeSet/;/^fn near(/,/^}/d' "$here/../stencil/inspect.rs" >shapes.rs
rustc --edition 2021 -O -Dwarnings --test bounds.rs -o tests
./tests >&2
rustc --edition 2021 -O -Dwarnings bounds.rs -o bounds
./bounds
