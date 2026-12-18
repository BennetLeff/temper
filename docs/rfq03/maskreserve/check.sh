#!/bin/sh
# Read-only review on the U324/U325 replay, using predicted R86.1 geometry.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
route=$(cd "${1:?U324 directory}" && pwd)
joint=$(cd "${2:?U325 directory}" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$route";shasum -a256 --quiet -c "$here/../rimland/route.sha256" "$here/analog.sha256")
(cd "$joint";shasum -a256 --quiet -c "$here/../rimland/outputs.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/search.sh" "$route"
sh "$here/art.sh" "$joint"
for f in grid.tsv mask.tsv nets.tsv;do cmp "art/$f" "$here/$f";done
sh "$here/limits.sh" "$route" "$joint"
for f in steps.tsv limits.tsv budget.tsv;do cmp "$f" "$here/$f";done
echo 'U335 verified R86.1 exposure, mask diameter scenarios and locked-via limits.'
