#!/bin/sh
# Call from the clockstitch replay with the original root and verified U357.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper checkout}" && pwd)
b=$(cd "${2:?U357 working copy}" && pwd)
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$here/../originals.sha256")
(cd "$here"; shasum -a256 --quiet -c results.sha256)
(cd "$here/../stencilreserve"; shasum -a256 --quiet -c results.sha256)
verify_parent(){
    (cd "$b"; shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256" "$here/../stencilreserve/inputs.sha256")
}
verify_parent
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
export HOME="$tmp/home" KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
mkdir home docs cache
sh "$here/prepare.sh" "$b"
shasum -a256 --quiet -c "$here/outputs.sha256"
cmp results.tsv "$here/results.tsv"
cp "$here/corners.rs" .
rustc -Adead_code -Dwarnings --edition 2021 -C overflow-checks=yes corners.rs -o corners
./corners >corners.tsv
cmp corners.tsv "$here/corners.tsv"
reject(){
    cp "$1" prior
    sed "$2" prior >"$1"
    if ./inspect >result 2>failure;then exit 1;fi
    grep -Fq "$3" failure || { head -4 failure;exit 1; }
    mv prior "$1"
}
reject new.gtp 's/^X205100000Y-48010000D03/X205101000Y-48010000D03/' '205101000'
reject new.gtp 's/0[.]570000/0.571000/g' 'wrong contour'
reject new.gtp 's/^X199250000Y-41690000D03/X199251000Y-41690000D03/' 'unrelated front paste change'
reject new.gtp 's/^%ADD46FreePoly0,0[.]000000/%ADD46FreePoly0,1.000000/' 'assertion'
reject art/controller-PTH.drl 's/^X205[.]8Y-48[.]01$/X205.79Y-48.01/' 'assertion'
sed 's/U428/U504/' "$here/../stencilreserve/drc.sh" >drc.sh
sh drc.sh
shasum -a256 --quiet -c "$here/outputs.sha256"
verify_parent
cat results.tsv corners.tsv
echo 'U504 verified nine equal U4 windows, 311 um web, two registration models and corner rounding. Trial only.'
