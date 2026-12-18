#!/bin/sh
# Read-only checks against U306, U298 and U307. No board edits here.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
route=$(cd "${1:?U306 routed directory}" && pwd)
base=$(cd "${2:?U298 parent}" && pwd)
joint=$(cd "${3:?U307 shaped trial}" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$route";shasum -a256 --quiet -c "$here/../viafan/route.sha256" "$here/analog.sha256")
(cd "$base";shasum -a256 --quiet -c "$here/../viafan/in2.sha256" "$here/../viafan/readers.sha256")
(cd "$joint";shasum -a256 --quiet -c "$here/../viafan/outputs.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/search.sh" "$route"
cmp moves.tsv "$here/moves.tsv"
head -31 moves.tsv >first.tsv
cmp first.tsv "$here/first.tsv"
head -27 moves.tsv |cmp - retained.tsv
sh "$here/proximity.sh" "$base"
cmp predicted.tsv "$here/predicted.tsv"
# Verify that applying only the five additions to U306 predicts the
# same geometry as applying all 32 moves to U298 in one pass.
tail -5 moves.tsv >additional.tsv
awk -f "$here/../viascan/model.awk" additional.tsv "$route/balanced/geometry.tsv" >direct
sort direct |cmp - after.tsv
sh "$here/grid.sh" "$route" "$joint"
cmp moves/mask.tsv "$here/mask.tsv"
cmp moves/grid.tsv "$here/grid.tsv"
cmp first/grid.tsv moves/grid.tsv
cmp floor/grid.tsv "$here/floor.tsv"
awk 'FNR==1{next} $9==1{a++} $10==1{b++} END{exit a!=12||b!=215}' first/mask.tsv
echo 'U315 verified 32 moves, 141 proximity comparisons and projected mask shifts.'
