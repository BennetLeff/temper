#!/bin/sh
# Disposable U193 trial only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../register"
root=${1:?original Temper root}
test -f .scratch && test -f register/post/planes.tsv || exit 1
identity(){
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    (cd "$root/worktrees/ctrl-c51/zapote/controller"; shasum -a 256 --quiet -c "$here/owner.sha256")
    (cd "$base"; shasum -a 256 --quiet -c results.sha256)
    (cd register; shasum -a 256 --quiet -c "$base/geometry.sha256")
    (cd register/balanced; shasum -a 256 --quiet -c saved.sha256)
}
identity
mkdir maskfit
cp -R register/adapters layout tools preparation check-board.sh .scratch maskfit/
cd maskfit
work=$PWD
shasum -a 256 --quiet -c "$here/readers.sha256"
shasum -a 256 --quiet -c "$base/../angular/readers.sha256"
sh "$here/adapt.sh"
shasum -a 256 --quiet -c "$here/adapters.sha256"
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
    cp ../../register/balanced/controller.kicad_pcb .
    cmp controller.kicad_sch ../../register/balanced/controller.kicad_sch
    cmp controller.kicad_dru ../../register/balanced/controller.kicad_dru
    touch .scratch
    run "$here/edit.py"
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    run ../adapters/rtd.py final
    cmp projection.tsv "$base/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
run "$here/pads.py" >pads.tsv
cmp pads.tsv "$here/pads.tsv"
sh inspect.sh "$here" "$root"
shasum -a 256 --quiet -c "$here/geometry.sha256"
./rim >rim.tsv
cmp rim.tsv "$here/rim.tsv"
for file in post/sweep.tsv post/solder.tsv post/trial.native;do
    cmp "$file" "../register/$file"
done
check_delta(){
    if diff "$1" "$2" >"$3";then exit 1;else test "$?" = 1;fi
    cmp "$3" "$here/$3"
}
for file in post/trial.nm post/export.nm post/all.tsv balanced/geometry.tsv evidence/layout-check.json;do
    name=${file##*/}
    check_delta "../register/$file" "$file" "${name%.tsv}.diff"
done
sort ../register/map.txt >prior.txt
sort map.txt >trial.txt
check_delta prior.txt trial.txt map.diff
for study in ../register .;do
    sed -e '/^; DRILL file /d' -e '/^; #@! TF.CreationDate,/d' "$study/post/controller.drl" >holes.drl
    if test "$study" = .;then check_delta prior.drl holes.drl drills.diff;else mv holes.drl prior.drl;fi
done
(cd balanced; shasum -a 256 --quiet -c saved.sha256)
cd ..
identity
echo 'U208 verified J12 and J7 trial geometry, four drill changes and both plane comparisons.'
