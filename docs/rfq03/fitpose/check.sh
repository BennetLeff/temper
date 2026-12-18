#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
out=$(mktemp)
trap 'rm -f "$out"' EXIT
python3 -IB test.py >"$out"
cmp "$out" results.tsv
cat "$out"
echo "U656–U658 verified six-row pose certificates and rejection controls. Physical insertion remains open."
