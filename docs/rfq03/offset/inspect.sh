#!/bin/sh
# Verify both exported copper planes and every shifted drill after the clock replay.
set -eu
test -f .scratch && test -f balanced/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
trial="$here/.."
root=$1
ctrl="$root/worktrees/ctrl-c51/zapote"
src="$ctrl/controller/evidence/c53-order/standard-vias/board"
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_CONFIG_HOME="$PWD/preparation" LC_ALL=C
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>measure.log || { tail -14 measure.log >&2;exit 1; }
}
sed 's/^for name in .*/for name in ("control", "balanced"):/' "$trial/clock/extract.py" >adapters/offset.py
run adapters/offset.py "$ctrl/controller"
cmp analog.txt "$trial/clock/nets.tsv"
mkdir post
(
    cd post
    touch .scratch
    cp ../balanced/artwork/controller.drl ../balanced/lands.tsv .
    run ../adapters/drills.py "$src/controller.kicad_pcb" ../original/controller.kicad_pcb ../balanced/controller.kicad_pcb
    ../drills >drills.tsv
    cmp drills.tsv "$trial/returns/drills.tsv"
    cmp trial.native ../last-holes/trial.native
    head -41 "$trial/underside/projection.tsv" >projection.tsv
    cat ../balanced/projection.tsv >>projection.tsv
    rustc --edition 2021 -Dwarnings ../adapters/verify.rs -o verify
    ./verify . >solder.tsv
    awk 'BEGIN{OFS="\t"} $1==209720000 && $2==26410000 {$1=209696000;$2=26430000;n++} {print} END{exit n!=1}' ../last-holes/export.nm >expected
    cmp expected export.nm
)
for program in all fourth sweep antipad;do
    sed -e 's/"complete"/"balanced"/g;s@last-holes/@post/@g' "$program.rs" >"after_$program.rs"
    case "$program" in all|fourth)
        sed '/if others.len() == 2/r '"$here/junction.rs" "after_$program.rs" >joined.rs
        mv joined.rs "after_$program.rs"
    ;;esac
    rustc --edition 2021 -O -Dwarnings "after_$program.rs" -o "after_$program"
    "./after_$program" >"post/$program.tsv"
done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
awk 'NR==1 || $1=="balanced"' post/all.tsv >post/strokes.tsv
awk 'NR==1 || $1=="balanced"' post/sweep.tsv >post/signals.tsv
awk 'NR==1 || $1=="balanced" || $1=="rounded"' post/antipad.tsv >post/openings.tsv
awk 'NR==1 || $1=="balanced"' holes.tsv >post/vias.tsv
# The supply and full clock controls compare directly with U122.
run "$here/project.py"
cp control/projection.tsv post/control.tsv
cp balanced/projection.tsv post/branches.tsv
(
    cd post
    mkdir -p ready/layout
    cp -R "$src" ready/
    cp -R "$ctrl/controller/layout/models3d" ready/layout/
    export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
    for name in complete balanced;do
        cp "../$name/controller.kicad_pcb" ready/board/
        kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o "$name.step" ready/board/controller.kicad_pcb >"$name.log" 2>&1 || { tail "$name.log";exit 1; }
        if grep -q 'Could not add 3D model' "$name.log";then tail "$name.log";exit 1;fi
    done
    (cd "$body";shasum -a 256 --quiet -c SHA256SUMS)
    "$py" -IB "$here/solids.py" "$body" >bodies.tsv
    rustc --edition 2021 -Dwarnings "$here/budget.rs" -o budget
    ./budget >budget.tsv
    for file in vias signals openings strokes solder control branches planes bodies cells budget;do
        cmp "$file.tsv" "$here/$file.tsv"
    done
)
echo 'Verified the offset trial, its DRC-clean failure control, exported copper, holes and local STEP bounds.'
