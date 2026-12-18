#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
rustc --edition 2021 -Dwarnings -O race.rs -o "$work/race"
cd "$work"
./race coarse >first
./race fine >second
cmp first second
cat first
