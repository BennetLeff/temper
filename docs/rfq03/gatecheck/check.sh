#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
seen=$(mktemp)
trap 'rm -f "$seen"' EXIT
sh run.sh >"$seen"
cmp results.txt "$seen"
cat "$seen"
