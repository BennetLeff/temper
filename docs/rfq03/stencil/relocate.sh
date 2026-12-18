#!/bin/sh
# In a nested disposable workspace, replay the same layout checks on the U34 move.
set -eu
test -f .scratch && test -f balanced/.scratch && test -f post/planes.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
mkdir moved
cp -R adapters layout tools preparation check-board.sh .scratch moved/
cd moved
work=$PWD
mkdir home temp docs cache balanced
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
export KICAD_CONFIG_HOME="$work/preparation"
(
    export variant=balanced
    cd balanced
    cp -R "$src/board/." .
    cp ../../balanced/controller.kicad_pcb .
    touch .scratch
    run "$here/relocate.py"
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    run ../adapters/seven.py final
    cmp projection.tsv "$here/../offset/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
# Reuse the four compiled U126 readers, in their original relative layout.
# Copy the controls because the readers write new stroke and polygon files.
cp -R ../revised ../refined ../complete ../control .
mkdir post
run adapters/offset.py "$1/worktrees/ctrl-c51/zapote/controller"
cmp analog.txt ../analog.txt
(
    cd post
    touch .scratch
    cp ../balanced/artwork/controller.drl .
    run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../../original/controller.kicad_pcb ../balanced/controller.kicad_pcb
    cmp trial.native ../../post/trial.native
    awk 'BEGIN{OFS="\t"} $1=="hole" && $2=="RTD_RAIL_OK" && $3==182400000 && $4==31700000 {$3=182190000;$4=31560000;n++} {print} END{exit n!=1}' ../../post/trial.nm | sort >expected
    sort trial.nm | cmp - expected
)
for program in all fourth sweep antipad;do
    "../after_$program" >"post/$program.tsv"
done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
cmp post/antipad.tsv ../post/antipad.tsv
if diff ../post/sweep.tsv post/sweep.tsv >separation.diff;then exit 1;else test "$?" = 1;fi
cmp separation.diff "$here/separation.diff"
run "$here/../offset/project.py"
cmp post/planes.tsv ../post/planes.tsv
awk '$1=="balanced" && $3=="RTD_RAIL_OK" {print}' post/all.tsv >lengths.tsv
awk '$3!="RTD_RAIL_OK"' ../post/all.tsv >control.tsv
awk '$3!="RTD_RAIL_OK"' post/all.tsv | cmp - control.tsv
