#!/bin/sh
# Replay the isolated U25 pulse response without touching any KiCad project.
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
rustc -O --edition 2021 -Dwarnings sweep.rs -o "$work/sweep"
(cd "$work"; ./sweep >seen)
cmp results.txt "$work/seen"
cat "$work/seen"
