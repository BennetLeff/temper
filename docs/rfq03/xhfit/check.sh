#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
out=$(mktemp)
trap 'rm -f "$out"' EXIT
python3 -IB fit.py >"$out"
cmp "$out" results.tsv
cat "$out"
python3 -IB test.py
