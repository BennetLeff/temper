#!/bin/sh
# Called from the controller replay after the rim variant, before cleanup.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original root}" && pwd)
parent=$(cd rim && pwd)
test -f .scratch
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$parent";shasum -a256 --quiet -c "$here/parent.sha256")
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir center narrow oblong
(cd center;sh "$here/build.sh" "$parent" "$root" 0.9)
(cd narrow;sh "$here/build.sh" "$parent" "$root" 0.84)
(cd oblong;sh "$here/build.sh" "$parent" "$root" oblong)
sh "$here/export.sh" "$parent"
cd plots
shasum -a256 --quiet -c "$here/outputs.sha256"
cmp plots.tsv "$here/plots.tsv"
for name in rim center narrow;do
    awk '$1!="Paste" || $2!="F" || $3!="U4" || $6!=$7' "$name.art" | sort >"$name.fixed"
    cmp rim.fixed "$name.fixed"
done
rustc --edition 2021 -Dwarnings --test "$here/bounds.rs" -o tests
./tests
rustc --edition 2021 -Dwarnings "$here/bounds.rs" -o bounds
./bounds >bounds.tsv
cmp bounds.tsv "$here/bounds.tsv"
identity
echo 'U234 checked three U4 grids, unchanged copper and joint displacement limits.'
sh "$here/../windowfit/check.sh" oblong.art
echo 'U243 verified equal-area U4 rectangles on the exported controller.'
