#!/bin/sh
# Rebuild U100 from the pinned order copy, then run the full J3 comparisons.
set -eu
export LC_ALL=C
extension=$(cd "$(dirname "$0")" && pwd)
export extension
current="$extension/../margins"
study="$current/../underside"
export previous="$study" current
here="$study/../placement"
cov="$here/../coverage"
root=$(cd "${1:?original Temper root}" && pwd)
ctrl="$root/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
dev=${KICAD_DEV_CLI:?pinned 10.99.0 executable}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
test "$(kicad-cli version)" = 10.0.4
echo "920e960f0e9aa45efc496ac3fe1c4151bbe63b3ef70f971913d6b959a7bd6eeb  $dev" | shasum -a 256 --quiet -c -
identity(){
    (cd "$extension";shasum -a 256 --quiet -c results.sha256)
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$ctrl"; shasum -a 256 --quiet -c "$here/rules.sha256")
    (cd "$src"
      echo 'aa2dca625e0f64356c0547f82ac79a20cc691d39a8cf46df1f6d6ad909420456  SHA256SUMS' | shasum -a 256 --quiet -c -
      shasum -a 256 --quiet -c SHA256SUMS)
    (cd "$here/..";shasum -a 256 --quiet -c coverage/results.sha256)
    (cd "$current";shasum -a 256 --quiet -c results.sha256)
    (cd "$study";shasum -a 256 --quiet -c results.sha256)
    (cd "$here";shasum -a 256 --quiet -c results.sha256)
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
mkdir adapters
cp "$study/measure.py" "$study/verify.rs" "$study/drills.py" "$study/cad.sh" adapters/
patch -s -p1 -F0 -i "$current/replay.patch"
mkdir -p cache docs home temp tools layout
while read -r _ file; do
    case "$file" in
        layout/*.py|tools/*.py) cp "$ctrl/$file" "$file";;
    esac
done < "$here/rules.sha256"
patch -s -p1 -F0 -i "$here/back.patch"
config(){
    export KICAD_CONFIG_HOME="$tmp/$1"
    mkdir -p "$KICAD_CONFIG_HOME/$2"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$KICAD_CONFIG_HOME/$2/"
    echo MaximumThreads=1 > "$KICAD_CONFIG_HOME/$2/kicad_advanced"
}
(
    export HOME="$tmp/home" TMPDIR="$tmp/temp" KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
    config preparation 10.0
    cp -R "$src/board" pcb
    cd pcb
    mkdir test
    touch .scratch
    run(){
        LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2> read.log || { tail -14 read.log >&2; exit 1; }
    }
    run "$cov/centers.py" "$cov/expanded.json" controller > center.log
    echo 'a9bd186c3d968a7fc66026a63d723f3e41ffb177068f3013e6bfa4323c826aee  test/controller.kicad_pcb' | shasum -a 256 --quiet -c -
    cp test/controller.kicad_pcb .
    run "$here/reverse.py"
    cmp reverse.tsv "$here/reverse.tsv"
    run "$here/plane.py"
    cmp plane.tsv "$here/plane.tsv"
    cd ..
    mv pcb original
    cp -R original base
    (cd base
     run "$study/change.py" final
     run "$study/measure.py" final
     cmp lands.tsv "$study/lands.tsv"
     tail -8 "$study/projection.tsv" > expected
     cmp projection.tsv expected)
    cp -R base final
    (cd final
     run "$current/shift.py" candidate
     run ../adapters/measure.py final)
    echo "Rebuilt U100"
    cmp final/lands.tsv "$current/lands.tsv"
    tail -8 "$current/projection.tsv" > expected
    cmp final/projection.tsv expected
    run "$current/inner.py" final > pre.tsv
    tail -8 "$current/inner.tsv" > expected
    tail -8 pre.tsv | cmp - expected
)
sh "$extension/boards.sh" "$root"
sh "$extension/audit.sh"
identity
