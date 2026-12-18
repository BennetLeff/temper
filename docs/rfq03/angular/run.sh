#!/bin/sh
set -eu
root=${1:?original Temper root}
export LC_ALL=C
test -f .scratch && test -f backvias/balanced/.scratch && test -f backvias/post/planes.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
identity(){
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    (cd "$here/../backvias"; shasum -a 256 --quiet -c results.sha256)
    (cd backvias; shasum -a 256 --quiet -c "$here/../backvias/geometry.sha256")
    (cd backvias/balanced; shasum -a 256 --quiet -c saved.sha256)
}
identity
mkdir angular
cp -R backvias/adapters layout tools preparation check-board.sh .scratch angular/
cd angular
work=$PWD
mkdir home temp docs cache balanced miss
shasum -a 256 --quiet -c "$here/readers.sha256"
export KICAD_CONFIG_HOME="$work/preparation"
(
    export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
    for variant in miss balanced;do
        cd "$work/$variant"
        cp -R "$src/board/." .
        cp ../../backvias/balanced/controller.kicad_pcb .
        cmp controller.kicad_sch ../../backvias/balanced/controller.kicad_sch
        cmp controller.kicad_dru ../../backvias/balanced/controller.kicad_dru
        touch .scratch
        run "$here/edit.py" "$variant"
        if test "$variant" = miss;then
            run ../adapters/rtd.py miss
            cmp projection.tsv "$here/miss.tsv"
            continue
        fi
        shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
        run ../adapters/rtd.py final
        cmp projection.tsv "$here/branches.tsv"
        # shellcheck disable=SC1091
        . ../check-board.sh
    done
)
sh "$here/inspect.sh" "$root"
(cd balanced; shasum -a 256 --quiet -c saved.sha256)
cd ..
identity
