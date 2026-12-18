#!/bin/sh
# Read-only addition to the archived pair review, with fresh native exports.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root}" && pwd)
(cd "$here/.."; shasum -a 256 --quiet -c "$here/basis.sha256")
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a 256 --quiet -c "$here/../margin/inputs.sha256")
mfg="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21"
archive="$mfg/owner-items/order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
s57="$mfg/board-of-record-s57/section"
ctrl="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
test "$(kicad-cli version)" = 10.0.4
for base in "$s57" "$ctrl"; do
    name=$(basename "$base")
    cp "$base.kicad_sch" .
    kicad-cli sch export netlist --format kicadxml -o "$name.xml" "$name.kicad_sch"
done
unzip -p "$archive" r8/REVIEW-bom.csv > bom.csv
unzip -p "$archive" r8/REVIEW-cpl.csv > cpl.csv
cp "$mfg/fab/bom-jlcpcb-order.csv" power-bom.csv
cp "$mfg/fab/cpl-jlcpcb-order.csv" power-cpl.csv
py=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
"$py" -IB "$here/../interface/export.py" "$s57.kicad_pcb" "$ctrl.kicad_pcb" > pins.tsv 2> export.log ||
    { cat export.log; exit 1; }
python3 -IB "$here/../pairing/parts.py" >> pins.tsv
rustc --edition 2021 -Dwarnings "$here/../pairing/audit.rs" -o audit
./audit
rustc --edition 2021 -Dwarnings "$here/phase.rs" -o phase
./phase > result
cat result
cmp result "$here/phase.txt"
mv pins.tsv original
reject() {
    sed "$1" original > pins.tsv
    if ./phase > rejected 2>&1; then exit 1; fi
    grep -Fq "$2" rejected
}
reject '/^controller.*U42.11.SN74/s/CM_CLK_LA/CM_CLK_HA/' 'pin U42.11'
reject '/^controller.*U42.13.SN74/s/RUN_EN/v3v3/' 'pin U42.13'
reject '/^controller.*U8.5.TCA/s/CM_LA_OK_RB/CM_HA_OK_RB/' 'pin U8.5'
reject '/^controller.bom.R72./s/C95177/C14675/' 'part R72'
reject '/^section.bom.U23./s/C7826/C10096/' 'part U23'
echo 'Rejected five changes to the phase path and part records.'
