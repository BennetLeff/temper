#!/bin/sh
# Reuse the U205 R43 scene in a separate directory, including its model library.
set -eu
test -f .scratch && test -f balanced/.scratch || exit 1
(cd balanced; shasum -a 256 --quiet -c saved.sha256)
prior="$PWD/../rescue/overlay/cad"
cmp ../rescue/balanced/controller.kicad_pcb "$prior/ready/board/controller.kicad_pcb"
mkdir fit
cd fit
touch .scratch
cp -R "$prior/ready" "$prior/catalog.json" "$prior/boards.json" "$prior/ready.step" .
for dir in evidence src STEP inputs;do ln -s "$prior/$dir" "$dir";done
cp ../balanced/controller.kicad_pcb ready/board/
export KICAD_CONFIG_HOME="$PWD/config"
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
test "$(kicad-cli version)" = 10.0.4
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o joined.step ready/board/controller.kicad_pcb >export.log 2>&1 || { tail export.log;exit 1; }
if grep -q 'Could not add 3D model' export.log;then tail export.log;exit 1;fi
cmp ../balanced/controller.kicad_pcb ready/board/controller.kicad_pcb
