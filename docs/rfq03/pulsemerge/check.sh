#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
rustc --edition 2021 -Dwarnings -O bounds.rs -o "$work/bounds"
"$work/bounds" >"$work/report"
cmp results.txt "$work/report"
cat "$work/report"
