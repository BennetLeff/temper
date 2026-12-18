#!/bin/sh
# U337 / U357 read-only parents. The U357 driver verifies the original inputs.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
a=$(cd "${1:?U337}" && pwd)
b=$(cd "${2:?U357}" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
(cd "$a"; shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256" "$here/../maskangle/native.sha256")
verify_parent(){
    (cd "$b"; shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256" "$here/inputs.sha256")
}
verify_parent
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
export HOME="$tmp/home" KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
mkdir home docs cache
sh "$here/build.sh" "$b"
shasum -a256 --quiet -c "$here/outputs.sha256"
sh "$here/compile.sh"
./inspect >result
cmp result "$here/results.tsv"
# Inputs have already passed the digest checks. Exercise the geometric
# checks independently with deliberately corrupted copies in scratch.
reject(){
    cp "$1" prior
    sed "$2" prior >"$1"
    if ./inspect >result 2>failure;then exit 1;fi
    grep -Fq "$3" failure || { head -4 failure;exit 1; }
    mv prior "$1"
}
reject new.gtp 's/^X205100000Y-48010000D03/X205101000Y-48010000D03/' '205101000'
reject new.gtp 's/0[.]495000/0.496000/g' 'wrong contour'
reject new.gtp 's/^X199250000Y-41690000D03/X199251000Y-41690000D03/' 'unrelated front paste change'
reject new.gtp 's/^%ADD46FreePoly0,0[.]000000/%ADD46FreePoly0,1.000000/' 'assertion'
reject art/controller-PTH.drl 's/^X205[.]8Y-48[.]01$/X205.79Y-48.01/' 'assertion'
sh "$here/drc.sh"
shasum -a256 --quiet -c "$here/outputs.sha256"
verify_parent
echo 'U428 verified nine equal-area stencil apertures, 410 um web and both registration bounds.'
