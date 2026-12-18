#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
identity(){
    (cd "$root"
    make hardware-baseline-check
    sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
    shasum -a256 --quiet -c "$here/inputs.sha256" "$here/../tapfit/inputs.sha256" "$here/../originals.sha256")
    (cd "$here"
    shasum -a256 --quiet -c results.sha256
    for dir in mounts tapfit mountfit;do (cd "../$dir";shasum -a256 --quiet -c results.sha256);done
    cd ..
    shasum -a256 --quiet -c coverage/results.sha256)
}
identity
cd "$tmp"
touch .scratch
sh "$here/board.sh" "$root"
rustc --edition 2021 -Dwarnings "$here/../tapfit/trial.rs" -o trial
p=${OCCT_PREFIX:-/opt/homebrew/opt/opencascade}
sed '/^int main(/,$d' "$here/../tapfit/occt.cpp" >primitives.h
c++ -std=c++17 -I"$tmp" -I"$p/include/opencascade" -L"$p/lib" -Wl,-rpath,"$p/lib" "$here/witness.cpp" -o occt \
  -lTKDESTEP -lTKXSBase -lTKPrim -lTKBO -lTKTopAlgo -lTKBRep -lTKG3d -lTKG2d -lTKMath -lTKernel
(cd "$root";"$tmp/trial" "$tmp/occt") > proof
sed -n '1,5p' proof > witness.txt
cat witness.txt
cmp "$here/witness.txt" witness.txt
identity
echo 'U549 verified 36 shaft clearances on the revised tab stack. Fit and manufacturing remain on hold.'
