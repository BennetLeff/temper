#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
observed=$(mktemp)

trap 'rm -f "$observed"' EXIT
node phases.cjs >"$observed"
cmp phases.tsv "$observed"
sh replay.sh >"$observed"
cmp results.txt "$observed"
cat "$observed"
sh mutations.sh
