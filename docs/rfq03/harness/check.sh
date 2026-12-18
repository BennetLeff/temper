#!/bin/sh
# All assembly edits and exports are disposable. The default checks the stored CAD run.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "$here/.." && pwd)
root=$(cd "${1:?original Temper root with worktrees}" && pwd)
case "${2:-}" in ""|--full|--trunk) ;; *) exit 2 ;; esac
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
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir config
export KICAD_CONFIG_HOME="$tmp/config"
touch .scratch
cp "$s57/section.kicad_pcb" .
patch -s -p1 -F0 -i "$trial/routing/wider.patch"
patch -s -p1 -F0 -i "$ord/pilot-r5/legend/reference-only.patch"
echo '4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b  section.kicad_pcb' | shasum -a256 --quiet -c -
"$kpy" -IB "$cov/boards.py" "$ctrl/controller/evidence/c53-order/standard-vias/board/controller.kicad_pcb" \
    "$ctrl/ui-board/pcb/ui.kicad_pcb" "$ctrl/ui-board/pcb/tab.kicad_pcb" section.kicad_pcb \
    "$root/hardware/native21-stage15b/section.kicad_pcb" > boards.json 2>read.log || { tail read.log; exit 1; }
"$py" -IB "$here/contacts.py" "$root/output/temper-sensor-r3/pcb/CHANGE-REQUEST.md" "$ord/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
cmp contacts.tsv "$here/contacts.tsv"
if test -n "${2:-}"; then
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
    "$py" -IB "$here/survey.py" "$ord" "$s57/board.step" "$r43"
    cmp paths.json "$here/paths.json"
    cmp measurements.tsv "$here/measurements.tsv"
    if test "$2" = --trunk; then
        "$py" -IB "$trial/trunk/measure.py" "$ord" "$s57/board.step" "$r43"
        cmp trial.tsv "$trial/trunk/trial.tsv"
        cmp curves.json "$trial/trunk/curves.json"
    fi
else
    cp "$here/measurements.tsv" "$here/paths.json" .
fi
rustc --edition 2021 -Dwarnings -O --test "$here/verify.rs" -o tests
./tests
rustc --edition 2021 -Dwarnings -O "$here/verify.rs" -o verify
./verify
"$py" -IB "$here/drawing.py"
cmp routes.svg "$here/routes.svg"
identity
echo 'HOLD. Trial geometry only. No cable, fan, board or release selected.'
