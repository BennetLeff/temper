#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
board=$(cd "${2:?compiled controller review}" && pwd)
ctrl="$root/worktrees/ctrl-c51/zapote/controller"
case "${3:-compiled}" in
    compiled) pin=sourceboard;ref=$here;mode=compiled;;
    shifted) pin=tailmove;ref=$here/shifted;mode=shifted;;
    *) exit 2;;
esac
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$root";make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$body";shasum -a256 --quiet -c SHA256SUMS)
    (cd "$ctrl";shasum -a256 --quiet -c "$here/owner.sha256")
    (cd "$KICAD10_3DMODEL_DIR";shasum -a256 --quiet -c "$here/shapes.sha256")
    (cd "$board";shasum -a256 --quiet -c "$here/../$pin/trial.sha256")
}
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir -p ready/layout
cp -R "$board" ready/board
cp -R "$ctrl/layout/models3d" ready/layout/
export KICAD_CONFIG_HOME="$work/config" KICAD_CACHE_HOME="$work/cache" KICAD_DOCUMENTS_HOME="$work/documents"
test "$(kicad-cli version)" = 10.0.4
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/pads.py" >anchors 2>read.log || { tail read.log; exit 1; }
cmp "$ref/anchors" anchors
cmp "$here/holes" holes
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o trial.step ready/board/controller.kicad_pcb >export.log 2>&1 || { tail export.log;exit 1; }
if grep -q 'Could not add 3D model' export.log; then tail export.log; exit 1; fi
cmp "$board/controller.kicad_pcb" ready/board/controller.kicad_pcb
"$py" -IB "$here/section.py" "$body" "$mode" >measurement
cat measurement
sh "$here/cover.sh" "$here" "$py" "$body"
cmp sections.tsv "$here/sections.tsv"
for record in measurement tails.tsv budget.tsv coverage.tsv pivots.tsv;do
    cmp "$record" "$ref/$record"
done
identity
if test "$mode" = compiled; then
    echo 'U597 verified the J3 midpoint and both straight-tail counterexamples. Physical seating remains open.'
else
    echo 'U603 verified the D2 and D4 clearance change in both models. Seating and manufacturing remain on hold.'
fi
