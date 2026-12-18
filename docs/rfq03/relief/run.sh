#!/bin/sh
# Disposable extension of U193. Preserve the exact project and readers.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original root}
test -f .scratch && test -f register/post/planes.tsv || exit 1
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$here/../register";shasum -a256 --quiet -c results.sha256)
    (cd register/balanced;shasum -a256 --quiet -c saved.sha256)
    (cd register;shasum -a256 --quiet -c "$here/../register/geometry.sha256")
}
identity
mkdir rescue
cp -R register/adapters layout tools preparation check-board.sh .scratch rescue/
cd rescue
work=$PWD
mkdir home temp docs cache balanced
shasum -a256 --quiet -c "$here/../angular/readers.sha256"
shasum -a256 --quiet -c "$here/readers.sha256"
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
    cp ../../register/balanced/controller.kicad_pcb .
    cmp controller.kicad_sch ../../register/balanced/controller.kicad_sch
    cmp controller.kicad_dru ../../register/balanced/controller.kicad_dru
    touch .scratch
    run "$here/edit.py"
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    run ../adapters/rtd.py final
    cmp projection.tsv "$here/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
sh "$here/inspect.sh" "$here" "$root"
shasum -a256 --quiet -c "$here/geometry.sha256"
cmp post/antipad.tsv ../register/post/antipad.tsv
cmp post/trial.native ../register/post/trial.native
for file in post/all.tsv post/trial.nm post/export.nm post/solder.tsv post/sweep.tsv holes.tsv stitches.tsv balanced/geometry.tsv;do
    name=${file##*/}
    out=${name%.tsv}.diff
    if diff "../register/$file" "$file" >"$out";then exit 1;else test "$?" = 1;fi
    cmp "$out" "$here/$out"
done
(cd balanced;shasum -a256 --quiet -c saved.sha256)
cd ..
identity
echo 'U211 verified four placement changes, two vias, one In2 bend and all controller projections.'
