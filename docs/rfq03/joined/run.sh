#!/bin/sh
# Disposable combined trial only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../maskfit"
relief="$here/../relief"
root=${1:?original Temper root}
test -f .scratch && test -f register/post/planes.tsv || exit 1
identity(){
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    (cd rescue; shasum -a256 --quiet -c "$relief/geometry.sha256")
    (cd rescue/balanced; shasum -a256 --quiet -c saved.sha256)
    (cd "$root/worktrees/ctrl-c51/zapote/controller"; shasum -a 256 --quiet -c "$base/owner.sha256")
    (cd "$base"; shasum -a 256 --quiet -c results.sha256)
    (cd "$relief"; shasum -a 256 --quiet -c results.sha256)
    (cd maskfit; shasum -a 256 --quiet -c "$base/geometry.sha256")
    (cd maskfit/balanced; shasum -a 256 --quiet -c saved.sha256)
}
identity
mkdir joined
cp -R register/adapters layout tools preparation check-board.sh .scratch joined/
cd joined
work=$PWD
shasum -a 256 --quiet -c "$base/readers.sha256"
shasum -a 256 --quiet -c "$base/../angular/readers.sha256"
sh "$base/adapt.sh"
shasum -a 256 --quiet -c "$base/adapters.sha256"
mkdir home temp docs cache balanced
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
export KICAD_CONFIG_HOME="$work/preparation"
(
    export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
    export variant=balanced
    cd balanced
    cp -R "$src/board/." .
    cp ../../maskfit/balanced/controller.kicad_pcb .
    cmp controller.kicad_sch ../../maskfit/balanced/controller.kicad_sch
    cmp controller.kicad_dru ../../maskfit/balanced/controller.kicad_dru
    touch .scratch
    run "$relief/edit.py"
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    run ../adapters/rtd.py final
    cmp projection.tsv "$relief/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
sh "$here/adapt.sh"
shasum -a256 --quiet -c "$here/adapters.sha256"
sh joined.sh "$here" "$root"
run "$base/pads.py" >pads.tsv
./rim >rim.tsv
sh "$here/check.sh"
cd ..
identity
echo 'U217 verified joined controller geometry, both independent deltas and plane coverage.'
