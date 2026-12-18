#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$1/rim.art" "$1/rim.nm" "$here/nets.rs" "$tmp/"
cd "$tmp"
sed '1,2d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >shapes.rs
rustc --edition 2021 -O -Dwarnings nets.rs -o nets
./nets >actual.tsv
cmp actual.tsv "$here/nets.tsv"
# A different net must fail even with an identical physical plot.
sed -i.bak '/R8[.]1$/s/pwm_lb/invalid/' rim.nm
if ./nets >mutated.tsv 2>failure;then exit 1;fi
grep -Fq 'different nets R8.1' failure
