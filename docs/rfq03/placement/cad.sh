#!/bin/sh
# Rebuild the U61 overlay from pinned R43 inputs in the temporary directory.
set -eu
export LC_ALL=C
study=$(cd "$(dirname "$0")" && pwd)
here="$study/../harness"
trial=$(cd "$here/.." && pwd)
root=$(cd "${1:?original Temper root with worktrees}" && pwd)
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
m="$ps/validation-plan/enclosure-fit"
mfg="$ps/validation-results/08-manufacturing-package/native-21"
s57="$mfg/board-of-record-s57"
ord="$mfg/owner-items/order"
ctrl="$root/worktrees/ctrl-c51/zapote"
r43="$root/output/temper-manufacturing-r43"
fit="$trial/connectors"
cov="$trial/coverage"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
identity() {
    (cd "$root"; make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/inputs.sha256"; shasum -a256 --quiet -c "$cov/inputs.sha256")
    (cd "$trial/trunk"; shasum -a256 --quiet -c results.sha256)
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    (cd "$trial"; shasum -a256 --quiet -c "$cov/results.sha256")
    (cd "$ps"; shasum -a256 --quiet -c "$fit/power.sha256")
    (cd "$mfg"; shasum -a256 --quiet -c "$trial/integration/orders.sha256")
    (cd "$s57"; shasum -a256 --quiet -c SHA256SUMS)
    (cd "$r43"; shasum -a256 --quiet -c "$fit/enclosure.sha256")
    (cd "$ord/body-rfq03"; shasum -a256 --quiet -c SHA256SUMS)
    (cd "$ctrl"; shasum -a256 --quiet -c "$ord/body-rfq03/input.sha256")
}
identity
test -f .scratch && test -f trial/result/controller.kicad_pcb
mkdir cad
cd cad
touch .scratch
cp "$s57/section.kicad_pcb" .
patch -s -p1 -F0 -i "$trial/routing/wider.patch"
patch -s -p1 -F0 -i "$ord/pilot-r5/legend/reference-only.patch"
echo '4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b  section.kicad_pcb' | shasum -a256 --quiet -c -
"$kpy" -IB "$cov/boards.py" "$ctrl/controller/evidence/c53-order/standard-vias/board/controller.kicad_pcb" \
    "$ctrl/ui-board/pcb/ui.kicad_pcb" "$ctrl/ui-board/pcb/tab.kicad_pcb" section.kicad_pcb \
    "$root/hardware/native21-stage15b/section.kicad_pcb" > boards.json 2>read.log || { tail read.log; exit 1; }
mkdir -p src inputs/native-21 evidence/ps3
jq -er '.items | select(length==228) | .[] | .sha256+"  "+.file' "$m/r43-catalog-bboxes.json" > steps.sha256
cp -R "$r43/STEP" "$r43/catalog.json" .
cp "$r43/src/"*.py src/
cp "$r43/inputs/native-21/BRINGUP-PROBES.md" inputs/native-21/
cp "$r43/evidence/ps3/"*.py evidence/ps3/
shasum -a256 --quiet -c steps.sha256
patch -s -p1 -F0 -i "$fit/guide.patch"
patch -s -p1 -F0 -i "$fit/domain.patch"
"$py" -IB "$fit/assembly.py"
"$py" -IB "$fit/rebase.py" "$s57/board.step" "$m"
export ctrl
sh "$cov/export.sh"
cp ../trial/result/controller.kicad_pcb ready/board/
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o moved.step ready/board/controller.kicad_pcb > export2.log 2>&1 || { tail -16 export2.log;exit 1; }
if grep -q 'Could not add 3D model' export2.log;then tail -16 export2.log; exit 1;fi
"$py" -IB "$study/leads.py" "$ord" "$s57/board.step" "$r43"
cmp fit.tsv "$study/fit.tsv"
cmp leads.tsv "$study/leads.tsv"
identity
