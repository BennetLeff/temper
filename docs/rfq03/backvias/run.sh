#!/bin/sh
set -eu
root=${1:?original Temper root}
export LC_ALL=C
test -f .scratch && test -f combined/balanced/.scratch && test -f combined/post/planes.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
mkdir backvias
cp -R combined/adapters layout tools preparation check-board.sh .scratch backvias/
cd backvias
work=$PWD
mkdir home temp docs cache balanced
export KICAD_CONFIG_HOME="$work/preparation"
(
    export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
    export variant=balanced
    cd balanced
    cp -R "$src/board/." .
    cp ../../combined/balanced/controller.kicad_pcb .
    touch .scratch
    run "$here/edit.py"
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    run ../adapters/rtd.py final
    cmp projection.tsv "$here/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
sh "$here/inspect.sh" "$root"
sh "$here/cad.sh" "$root"
