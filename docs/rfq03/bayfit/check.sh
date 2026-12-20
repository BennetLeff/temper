#!/usr/bin/env bash
# Replay the failed mechanical fit and the isolated placement experiment.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE
h=$(cd "$(dirname "$0")" && pwd -P)
root=$(cd "${1:?original Temper root}" && pwd -P)
u=$h/../unified
c=$root/worktrees/ctrl-c51/zapote
body=$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03
C=$root/output/temper-manufacturing-r43
k=/Applications/KiCad/KiCad.app/Contents
export K=${KICAD_PYTHON:-$k/Frameworks/Python.framework/Versions/Current/bin/python3}
O=${OCP_PY:-$root/output/temper-airflow-r1/.venv/bin/python}
L=$k/SharedSupport/footprints
export KICAD10_3DMODEL_DIR=$k/SharedSupport/3dmodels
test "$(kicad-cli version)" = 10.0.4
guard(){
    (cd "$root"
     make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$h/inputs.sha256"
     shasum -a256 --quiet -c "$h/../interface/inputs.sha256")
    (cd "$c"; shasum -a256 --quiet -c "$body/input.sha256")
    (cd "$h/.."; shasum -a256 --quiet -c "$h/parents.sha256")
}
guard
if test $# = 2; then
    mkdir "$2"
    cd "$2"
else
    test $# = 1
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    cd "$tmp"
fi
touch .bayfit
mkdir -p config/10.0
cp "${KICAD_CONFIG_HOME:-$HOME/Library/Preferences/kicad}"/10.0/{fp-lib-table,sym-lib-table} config/10.0/
echo MaximumThreads=3 > config/10.0/kicad_advanced
export KICAD_CONFIG_HOME=$PWD/config
(cd "$u"; shasum -a256 --quiet -c archive.sha256)
unzip -q "$u/Temper-Unified-Study.zip"
cd Temper-Unified-Study
shasum -a256 --quiet -c manifest.sha256
shasum -a256 --quiet -c "$u/copper.sha256"
touch .scratch
"$K" -IB "$u/prepare.py" export >placed 2>io.log
"$K" -IB "$h/../recovery/copper.py" --all-copper >polys 2>>io.log
"$K" -IB "$h/lands.py" candidate-libs/TerminalBlock_Wuerth.pretty/*74650074* \
    "$L/Connector_JST.pretty/JST_XH_B8B-XH-A_1x08_P2.50mm_Vertical.kicad_mod" \
    "$L/Connector_Molex.pretty/Molex_Micro-Fit_3.0_43045-1212_2x06_P3.00mm_Vertical.kicad_mod" >lands 2>>io.log
cmp lands "$h/lands.txt"
rustc -Dwarnings -O --edition 2021 "$h/screen.rs" -o screen
./screen >screen.txt
diff -u "$h/screen.txt" screen.txt
mkdir layout
cp -R "$c/controller/evidence/c53-order/standard-vias/board" .
cp -R "$c/controller/layout/models3d" layout/
"$K" -IB "$h/holes.py" >holes 2>>io.log
jq -r '.[]|select(.name|test("^electronics_(native21_standoff_H|controller_snap_support_)"))|[.name,.bbox[]]|map(tostring)|join(" ")' "$C/catalog.json" > supports
kicad-cli pcb export step --no-dnp --user-origin 0x0mm --component-filter U70 -o power.step section.kicad_pcb >power.log 2>&1
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o ctrl.step board/controller.kicad_pcb >ctrl.log 2>&1
if grep 'Could not add 3D model' ctrl.log power.log; then exit 1; fi
rustc -Dwarnings -O --edition 2021 "$h/fit.rs" -o fit
./fit "$O" -IB "$h/step.py" "$body" "$C"/STEP/parts/electronics_{J13_barrier,blower_Delta_BFB1012VH}.step >fit.tsv
diff -u "$h/fit.tsv" fit.tsv
shasum -a256 --quiet -c manifest.sha256
cd ..
bash "$h/trial.sh"
(cd trial; shasum -a256 --quiet -c "$h/trial.sha256"; cmp results.txt "$h/results.txt"; cmp added.tsv "$h/added.tsv")
rustc -Dwarnings -O --edition 2021 "$h/paths.rs" -o paths
./paths Temper-Unified-Study trial >paths.tsv
diff -u "$h/paths.tsv" paths.tsv
rustc -Dwarnings -O --edition 2021 "$h/return.rs" -o returns
./returns Temper-Unified-Study trial >return.tsv
diff -u "$h/return.tsv" return.tsv
bash "$h/outputs.sh" "$body" "$O"
guard
echo 'Reproduced the R43 conflict and the separate bench layout. No native DRC or hardware release.'
