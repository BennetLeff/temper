#!/bin/sh
set -eu
export LC_ALL=C
study=$(cd "$(dirname "$0")" && pwd)
base="$study/../frontdrill"
parent=$(cd "$1" && pwd)
root=$(cd "$2" && pwd)
(cd "$parent";shasum -a256 --quiet -c "$study/in2.sha256" "$study/readers.sha256")
sh "$base/geometry.sh" "$parent" "$root"
awk -f "$study/../viascan/model.awk" moves.tsv "$parent/balanced/geometry.tsv" >prediction
sort prediction >ordered
sort balanced/geometry.tsv | cmp - ordered
sh "$base/inspect.sh" "$parent" "$root" retained
sh "$study/delta.sh" "$parent"
sh "$base/risk.sh" "$parent"
cmp retained-pairs.tsv "$study/../viascan/predicted.tsv"
echo 'U306 matched all moved items, projected returns, drill centers and 121 proximity rows.'
