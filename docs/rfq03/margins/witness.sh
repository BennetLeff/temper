#!/bin/sh
# Test paired deviations on the STEP models of the previous and current variants.
set -eu
root=${1:?Temper root}
test -f .scratch && test -f base/.scratch && test -f cad/.scratch || exit 1
order="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$PWD/cad/kicad" "$kpy" -IB "${current:?}/fields.py" > fields.tsv 2> fields.log || { tail fields.log; exit 1; }
cmp fields.tsv "$current/fields.tsv"
cd cad
export KICAD_CONFIG_HOME="$PWD/kicad"
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
cp ../base/controller.kicad_pcb ready/board/
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o base.step ready/board/controller.kicad_pcb > base.log 2>&1 || { tail base.log; exit 1; }
if grep -q 'Could not add 3D model' base.log; then tail base.log; exit 1; fi
"$py" -IB "${current:?}/witness.py" "$order/body-rfq03" base.step reverse.step > witness.tsv
cmp witness.tsv "$current/witness.tsv"
