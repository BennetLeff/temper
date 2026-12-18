#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$root"
make hardware-baseline-check
sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
identity(){
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    shasum -a256 --quiet -c "$here/../originals.sha256"
    for study in fasteners stack matching seat tapfit;do
        (cd "$here/../$study"; shasum -a256 --quiet -c results.sha256)
        shasum -a256 --quiet -c "$here/../$study/inputs.sha256"
    done
}
identity
sh "$here/../fasteners/check.sh" "$root" >"$tmp/fasteners"
sh "$here/../tapfit/check.sh" "$root" >"$tmp/tapfit"
rustc --edition 2021 -Dwarnings --test "$here/screen.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -Dwarnings "$here/screen.rs" -o "$tmp/screen"
"$tmp/screen" "$here/catalog.tsv" >"$tmp/results.txt"
diff -u "$here/results.txt" "$tmp/results.txt"
rustc --edition 2021 -Dwarnings "$here/../tapfit/trial.rs" -o "$tmp/trial"
p=${OCCT_PREFIX:-/opt/homebrew/opt/opencascade}
sed '/^int main(/,$d' "$here/../tapfit/occt.cpp" >"$tmp/primitives.h"
c++ -std=c++17 -I"$tmp" -I"$p/include/opencascade" -L"$p/lib" -Wl,-rpath,"$p/lib" "$here/witness.cpp" -o "$tmp/occt" \
  -lTKDESTEP -lTKXSBase -lTKPrim -lTKBO -lTKTopAlgo -lTKBRep -lTKG3d -lTKG2d -lTKMath -lTKernel
"$tmp/trial" "$tmp/occt" >"$tmp/proof"
sed -n '1,6p' "$tmp/proof" >"$tmp/witness.txt"
diff -u "$here/witness.txt" "$tmp/witness.txt"
cat "$tmp/results.txt" "$tmp/witness.txt"
identity
echo 'U501 verified the tab screw stack and H5 projected bearing envelope. Hold pending physical and process evidence.'
