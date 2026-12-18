#!/bin/sh
# Export the RFQ controller with its own project models in the scratch directory.
set -eu
: "${ctrl:?}"
test -f .scratch
mkdir -p ready/layout
cp -R "$ctrl/controller/evidence/c53-order/standard-vias/board" ready/
cp -R "$ctrl/controller/layout/models3d" ready/layout/
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
test "$(kicad-cli version)" = 10.0.4
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o ready.step ready/board/controller.kicad_pcb > export.log 2>&1 || { tail -16 export.log; exit 1; }
if grep -q 'Could not add 3D model' export.log; then tail -16 export.log; exit 1; fi
