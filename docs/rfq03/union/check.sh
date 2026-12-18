#!/bin/sh
# Apply the verified U243 stencil delta to the verified U240 route.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent=$(cd rimnext && pwd)
root=$(cd "${1:?original root}" && pwd)
test -f .scratch && test -f "$parent/.scratch"
identity(){
    for dir in "$here" "$here/../windows" "$here/../rimnext";do
        (cd "$dir";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$parent";shasum -a256 --quiet -c "$here/parent.sha256" "$here/../rimnext/geometry.sha256")
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir oblong
export here
# Keep the U243 builder, selecting U240 as the sole parent.
# shellcheck disable=SC2016
sed 's/^here=.*/:/' "$here/../windows/build.sh" >build.sh
(cd oblong; sh ../build.sh "$parent" "$root" oblong)
# Check each of the six copper layers against U240. Decode only this board
# and compare all six mask, paste and drill outputs against U243.
sed -e 's/"rim", "center", "narrow", "oblong"/"oblong",/' \
    -e 's/for name in rim center narrow oblong/for name in rim oblong/' \
    -e '/^python3 -IB source\/stencil\/readback.py$/q' "$here/../windows/export.sh" >export.sh
# shellcheck disable=SC2016
sed 's/^here=.*/:/' export.sh >plot.sh
sh plot.sh "$parent"
cd plots
grep '^oblong' "$here/../windows/plots.tsv" >expected
tail -n +2 plots.tsv | cmp - expected
grep '  oblong.art$' "$here/../windows/oblong.sha256" | shasum -a256 --quiet -c -
(cd ../oblong/balanced;shasum -a256 --quiet -c saved.sha256;shasum -a256 controller.kicad_pcb)
identity
echo 'U248 matched all six U240 copper layers and all six U243 stencil, mask and drill outputs.'
