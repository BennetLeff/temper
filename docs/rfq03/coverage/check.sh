#!/bin/sh
# Identity, inventory and evidence checks. Success preserves the recorded hold.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "$here/.." && pwd)
root=$(cd "${1:?Temper root with worktrees}" && pwd)
case "${2:-}" in ""|--full) ;; *) exit 2 ;; esac
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
mfg="$ps/validation-results/08-manufacturing-package/native-21"
ord="$mfg/owner-items/order"
s57="$mfg/board-of-record-s57"
ctrl="$root/worktrees/ctrl-c51/zapote"
r43="$root/output/temper-manufacturing-r43"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
identity() {
    (cd "$root"; make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/inputs.sha256")
    (cd "$trial"; shasum -a256 --quiet -c "$here/results.sha256")
    (cd "$ps"; shasum -a256 --quiet -c "$trial/connectors/power.sha256")
    (cd "$r43"; shasum -a256 --quiet -c "$trial/connectors/enclosure.sha256")
    (cd "$mfg"; shasum -a256 --quiet -c "$trial/integration/orders.sha256"
     cd "$s57"; shasum -a256 --quiet -c SHA256SUMS)
    (cd "$ord/body-rfq03"; shasum -a256 --quiet -c SHA256SUMS; shasum -a256 --quiet -c local.sha256)
    (cd "$ctrl"; shasum -a256 --quiet -c "$ord/body-rfq03/input.sha256")
}
identity
sh "$trial/native/report.sh"
sh "$trial/parts/check.sh" "$ord"
sh "$trial/panel/check.sh" "$root"
if test "${2:-}" = --full; then
    sh "$trial/native/check.sh" "$root"
    sh "$here/strict.sh" "$root"
    sh "$ord/body-rfq03/check.sh" "$ctrl"
    sh "$trial/connectors/check.sh" "$root" --coverage
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
export KICAD_CONFIG_HOME="$tmp/config"
mkdir config
cp "$s57/section.kicad_pcb" .
patch -s -p1 -F0 -i "$trial/routing/wider.patch"
patch -s -p1 -F0 -i "$ord/pilot-r5/legend/reference-only.patch"
echo '4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b  section.kicad_pcb' | shasum -a256 --quiet -c -
"$kpy" -IB "$here/boards.py" "$ctrl/controller/evidence/c53-order/standard-vias/board/controller.kicad_pcb" \
    "$ctrl/ui-board/pcb/ui.kicad_pcb" "$ctrl/ui-board/pcb/tab.kicad_pcb" section.kicad_pcb \
    "$root/hardware/native21-stage15b/section.kicad_pcb" > boards.json 2>read.log || { tail read.log; exit 1; }
cp "$here/registered.json" "$here/fit.json" .
inventory() {
    "$py" -IB "$here/inventory.py" "$ps" "$trial" "$r43" "$1"
}
inventory fresh.tsv
rustc -O --edition 2021 -Dwarnings --test "$here/audit.rs" -o tests
./tests
rustc -O --edition 2021 -Dwarnings "$here/audit.rs" -o audit
./audit "$here/coverage.tsv" fresh.tsv fresh.html
cmp fresh.html "$here/coverage.html"
reject() {
    cp "$1" saved.json
    jq "$2" saved.json > "$1"
    if cmp -s saved.json "$1"; then exit 1; fi
    if inventory bad.tsv > bad.log 2>&1; then
        if ./audit "$here/coverage.tsv" bad.tsv bad.html >> bad.log 2>&1; then echo "Accepted $2" >&2; exit 1; fi
        grep -q 'panicked' bad.log
    else
        grep -Eq 'AssertionError|KeyError' bad.log || { tail bad.log; exit 1; }
    fi
    mv saved.json "$1"
}
reject boards.json 'del(.r8.refs.U14)'
reject boards.json '.r8.refs.J9.angle=0'
reject boards.json '(.stage15b.refs.J4.pads[] | select(.[0]=="1") | .[1])="bias_good_j4"'
reject registered.json '.close[0][2]=1.5'
reject registered.json '.corridors.J15[1]=["added obstacle"]'
reject registered.json 'del(.ends[0])'
reject fit.json 'del(.interfaces[2])'
reject fit.json '.hits[0].distance_mm=2'
echo 'Rejected eight changes to board, route, clearance and fit inputs.'
identity
echo 'Coverage replay complete. No board selection, fit approval or release.'
