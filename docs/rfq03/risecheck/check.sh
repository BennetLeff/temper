#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
record=$(mktemp)
trap 'rm -f "$record"' EXIT
shasum -a 256 --quiet -c results.sha256
{
    node timing.cjs
    node line.cjs
    node loading.cjs
} >"$record"
cmp results.txt "$record"
cat "$record"
