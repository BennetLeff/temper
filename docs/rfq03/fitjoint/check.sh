#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
out=$(mktemp)
trap 'rm -f "$out"' EXIT
python3 -IB test.py >"$out"
cmp results.tsv "$out"
cat "$out"
echo 'U674–U675 verified 32 pairs per pose and a conflicting pair of isolated witnesses. No physical fit established.'
