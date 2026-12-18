#!/bin/sh
# Optional review drawing. Read only the U357 Excellon file, normalize its
# timestamps just as in stencilreserve/build.sh and verify the exact result.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
b=$(cd "${1:?U357 directory}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$here"
shasum -a256 --quiet -c results.sha256 compare.sha256
sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad/d;/^; DRILL file KiCad .* date /d;/^; #@! TF.CreationDate,/d' "$b/plotted/art/controller-PTH.drl" >"$tmp/drills"
grep '  drills$' outputs.sha256 >"$tmp/plot.sha256"
(cd "$tmp"; shasum -a256 --quiet -c plot.sha256)
rustc -Dwarnings --edition 2021 plot.rs -o "$tmp/compare"
"$tmp/compare" "$tmp/drills" >"$tmp/compare.svg"
cmp "$tmp/compare.svg" compare.svg
