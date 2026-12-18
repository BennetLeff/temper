#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
(cd ../grantrace && shasum -a 256 --quiet -c results.sha256)
observed=$(mktemp)
trap 'rm -f "$observed"' EXIT
sh run.sh >"$observed"
cmp results.tsv "$observed"
cat "$observed"
