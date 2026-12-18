#!/bin/sh
# Apply the U183 editor and readers to the revised set of three poses.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../angular"
root=${1:?original Temper root}
test -f .scratch && test -f angular/post/planes.tsv || exit 1
identity(){
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    (cd "$base"; shasum -a 256 --quiet -c results.sha256)
    (cd angular; shasum -a 256 --quiet -c "$base/geometry.sha256")
    (cd angular/balanced; shasum -a 256 --quiet -c saved.sha256)
}
identity
mkdir register
cp -R angular/adapters layout tools preparation check-board.sh .scratch register/
cd register
shasum -a 256 --quiet -c "$base/readers.sha256"
shasum -a 256 --quiet -c "$here/readers.sha256"
# Preserve the U183 fail-closed inventory checks. The updated list has six
# rear pads, each with a single dedicated track. No through holes move.
{
    sed -e 's/U168/U184/' -e '/^import sys/d' -e '/^variant = /,$d' "$base/edit.py"
    echo 'moves_by_part = ['
    awk 'NR > 1 {
        if ($1 !~ /^(C42|C45|D2)$/ || NF != 5) exit 1
        printf "    (\"%s\", (%d, %d), %d, %d),\n", $1,$2,$3,$4,$5
    } END {if (NR != 4) exit 1}' "$here/poses.tsv"
    echo ']'
    sed -n '/^for ref, origin,/,$p' "$base/edit.py" |
        sed -e 's/(6 if variant == "miss" else 10)/6/' -e 's/(13 if variant == "miss" else 15)/6/'
} >edit.py
sh "$here/adapt.sh"
shasum -a 256 --quiet -c "$here/adapters.sha256"
{
    sed '/^    let results = /,$d' adapters/verify.rs
    echo '    controls(&pads, dir); }'
    cat "$here/controls.rs"
} >controls.rs
rustc --edition 2021 -Dwarnings controls.rs -o controls
./controls ../angular/balanced >controls.tsv
cmp controls.tsv "$here/controls.tsv"
work=$PWD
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
    cp ../../angular/balanced/controller.kicad_pcb .
    cmp controller.kicad_sch ../../angular/balanced/controller.kicad_sch
    cmp controller.kicad_dru ../../angular/balanced/controller.kicad_dru
    touch .scratch
    run ../edit.py
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    run ../adapters/rtd.py final
    cmp projection.tsv "$here/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
sh inspect.sh "$here" "$root"
# Exclude only the exporter timestamps from the complete Excellon comparison.
for study in ../angular .;do
    sed -e '/^; DRILL file /d' -e '/^; #@! TF.CreationDate,/d' "$study/post/controller.drl" >holes.drl
    if test "$study" = .;then cmp holes.drl prior.drl;else mv holes.drl prior.drl;fi
done
(cd balanced; shasum -a 256 --quiet -c saved.sha256)
cd ..
identity
echo 'U193 registration placement, eight rear branches and all unchanged drills verified.'
