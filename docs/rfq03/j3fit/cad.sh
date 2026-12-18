#!/bin/sh
# Re-export both controllers and reuse the exact U126 OpenCascade measurements.
set -eu
test -f .scratch && test -f balanced/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
root=$1
ctrl="$root/worktrees/ctrl-c51/zapote/controller"
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
export KICAD_CONFIG_HOME="$PWD/preparation"
mkdir -p cad/layout
cp -R "$ctrl/evidence/c53-order/standard-vias/board" cad/
cp -R "$ctrl/layout/models3d" cad/layout/
for name in parent trial;do
    dir=balanced
    if test "$name" = parent;then dir=../j7/balanced;fi
    cp "$dir/controller.kicad_pcb" cad/board/
    kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o "$name.step" cad/board/controller.kicad_pcb >"$name.log" 2>&1 || { tail "$name.log";exit 1; }
    if grep -q 'Could not add 3D model' "$name.log";then tail "$name.log";exit 1;fi
done
(cd "$body";shasum -a 256 --quiet -c SHA256SUMS)
sed -e '/^# For any/,$d' -e 's/measure("complete")/measure("parent")/;s/measure("balanced")/measure("trial")/' \
    -e 's/0.040 if ref.*/0.078 if ref == "J3" else 0.039 if ref in parts[:4] else 0.122 if ref == "D3" else 0.045 if ref == "D5" else 0/' \
    "$here/../offset/solids.py" >solids.py
"$py" -IB solids.py "$body" >bodies.tsv
rustc --edition 2021 -Dwarnings "$here/budget.rs" -o budget
./budget >budget.tsv
