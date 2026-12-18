#!/bin/sh
# Append to the scratch replay after stencil/audit.sh and j7/locate.sh.
set -eu
test -f .scratch && test -f j7/post/planes.tsv && test -f j7/balanced/stable.json || exit 1
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
(cd j7/balanced;shasum -a 256 --quiet -c saved.sha256)
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
mkdir j3fit
cp -R j7/adapters layout tools preparation check-board.sh .scratch j3fit/
cd j3fit
work=$PWD
mkdir home temp docs cache
export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}" CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
export KICAD_CONFIG_HOME="$work/preparation" LC_ALL=C
for variant in balanced miss;do
    mkdir "$variant"
    (
        cd "$variant"
        cp -R "$src/board/." .
        cp ../../j7/balanced/controller.kicad_pcb .
        touch .scratch
        run "$here/place.py" "$variant"
        shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
        run ../adapters/ten.py final
        if test "$variant" = miss;then variant=control;fi
        # shellcheck disable=SC1091
        . ../check-board.sh
    )
done
sh "$here/read.sh" "$root"
sh "$here/stencil.sh"
sh "$here/cad.sh" "$root"
for file in bodies.tsv branches.tsv budget.tsv lengths.tsv mask.txt openings.tsv planes.tsv plots.tsv signals.tsv solder.tsv vias.tsv;do
    cmp "$file" "$here/$file"
done
echo 'J3 placement, control, copper, drill, stencil and STEP checks reproduced.'
