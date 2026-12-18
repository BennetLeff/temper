#!/bin/sh
# Run in the controller scratch tree after the U298 trial.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent="$PWD/rimin2"
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    for folder in viafan viascan frontdrill assembled rimin2;do
        (cd "$here/../$folder";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$parent";shasum -a256 --quiet -c "$here/in2.sha256" "$here/readers.sha256")
}
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir routed joint
(
    cd routed
    sh "$here/apply.sh" "$parent" "$root"
    sh "$here/review.sh" "$parent" "$root"
    shasum -a256 --quiet -c "$here/route.sha256"
)
cd joint
sh "$here/joint.sh" "$work/routed" "$root"
shasum -a256 --quiet -c "$here/outputs.sha256"
cmp plots/contacts.tsv "$here/contacts.tsv"
echo 'U307 combined the In2 rim route, 27 via moves and equal-area apertures.'
sh "$here/mask.sh" "$PWD/plots" "$work/routed/moves.tsv" "$PWD/grid.tsv" >mask.tsv
cmp mask.tsv "$here/mask.tsv"
cmp grid.tsv "$here/grid.tsv"
identity
echo 'U308 verified both mask layers across 7845 and 31417 offsets each.'
sh "$here/nets.sh" "$PWD/plots"
sh "$here/../maskmoves/check.sh" "$work/routed" "$parent" "$work/joint"
sh "$here/../registerdisk/check.sh" "$work/joint/plots" u307
