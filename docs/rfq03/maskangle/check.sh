#!/bin/sh
# U337 shaped board and its own plotted masks, via inventory and net labels.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "${1:?U337 directory}" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$trial";shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256" "$here/native.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/run.sh" "$trial" >actual
cat "$here/envelope.tsv" "$here/thresholds.tsv" |cmp - actual
cmp "$here/exposure.tsv" exposure.tsv
cat tests.log
echo 'U351 verified continuous rigid mask limits, locked exposure and signed registration controls.'
