#!/bin/sh
set -eu
test -f .scratch && test -f moved/balanced/.scratch && test -f moved/post/planes.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
mkdir j7
cp -R adapters layout tools preparation check-board.sh .scratch j7/
cd j7
work=$PWD
mkdir home temp docs cache balanced
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
export KICAD_CONFIG_HOME="$work/preparation"
(
    export variant=balanced
    cd balanced
    cp -R "$src/board/." .
    cp ../../moved/balanced/controller.kicad_pcb .
    touch .scratch
    run "$here/windows.py"
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    sed 's/else 7) and all(/else 10) and all(/' ../adapters/seven.py >../adapters/ten.py
    run ../adapters/ten.py final
    cmp projection.tsv "$here/../offset/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
