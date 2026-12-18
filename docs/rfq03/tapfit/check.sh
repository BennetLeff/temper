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
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    shasum -a 256 --quiet -c "$here/inputs.sha256"
}
identity
k=output/temper-knob-contract/wp2/r5.4-cap-only
pdftotext -layout "$k/build/drawing-coupon-5052.pdf" "$tmp/drawing"
grep -Fq 'at (+29.5, +0.0)' "$tmp/drawing"
grep -Fq '3.0 +-0.15' "$tmp/drawing"
grep -Fq "8.4 +0.1/0" "$tmp/drawing"
grep -Fq '29.5 moved from 28.0 to clear a pocket' output/temper-knob-contract/CAD-WORKFLOW.md
grep -Fq 'P["tap_r"] + 0.4' "$k/src/drawings.py"
cmp "$k/STEP/a54cap-parts/fascia_coupon_5052.step" "$k/build/fascia-coupon-5052.step"
rustc --edition 2021 -Dwarnings --test "$here/trial.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -Dwarnings "$here/trial.rs" -o "$tmp/trial"
p=${OCCT_PREFIX:-/opt/homebrew/opt/opencascade}
c++ -std=c++17 -I"$p/include/opencascade" -L"$p/lib" -Wl,-rpath,"$p/lib" "$here/occt.cpp" -o "$tmp/occt" \
  -lTKDESTEP -lTKXSBase -lTKPrim -lTKBO -lTKTopAlgo -lTKBRep -lTKG3d -lTKG2d -lTKMath -lTKernel
"$tmp/trial" "$tmp/occt" > "$tmp/results.txt"
diff -u "$here/results.txt" "$tmp/results.txt"
identity
echo 'TAPFIT_U212_U214_OK model trial only, hold remains'
