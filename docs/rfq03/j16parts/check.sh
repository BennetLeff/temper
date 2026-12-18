#!/bin/sh
# Run in a new scratch under the verified U510 replay. The original RFQ stays frozen.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original root}" && pwd)
board=$(cd "${2:?combined U510 directory}" && pwd)
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order"
quote="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc"
identity(){
    (cd "$root";make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$here/../fieldcheck";shasum -a256 --quiet -c sources.sha256)
    (cd "$board";shasum -a256 --quiet -c "$here/../j4split/merged.sha256" "$here/sidecars.sha256")
    (cd "$src";shasum -a256 --quiet -c "$here/../fieldcheck/controller.sha256")
    (cd "$quote";echo '8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c  Temper-RFQ03-QUOTE-ONLY.zip' | shasum -a256 --quiet -c -)
}
identity
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
test "$(kicad-cli version)" = 10.0.4
unzip -q "$quote/Temper-RFQ03-QUOTE-ONLY.zip"
shasum -a256 --quiet -c CONTENTS.sha256
cmp "$src/standard-vias/REVIEW-cpl.csv" r8/REVIEW-cpl.csv
cp "$src/temperature-r8/evidence/export.csv" "$src/standard-vias/REVIEW-bom.csv" .
cp "$here/../fieldcheck/audit.rs" "$here/../fieldcheck/differences.tsv" "$here/../j4source/sourcing.tsv" .
patch -F0 -p1 -s -i "$here/fields.patch"
rustc --edition 2021 -Dwarnings audit.rs -o audit
mkdir base u21 all
cp "$board/controller.kicad_sch" "$board/controller.kicad_pcb" base/
# Reuse the original field scanner, the three KiCad export groups and eleven controls verbatim.
sed -n '/^kicad_export() {$/,/^reject all\/controller.kicad_pcb /p' "$here/../fieldcheck/check.sh" >replay.sh
test "$(grep -c '^reject ' replay.sh)" = 11
# shellcheck disable=SC1091
. ./replay.sh
echo 'U526 reconciled 343 quoted references plus J16. Preserved the original quote.'
reject all/fields.txt 's/j_feedback/j4/'
reject all/pos.csv '/^"J16",/s/221.225000/221.250000/'
reject all/pos.csv '/^"C44",/s/bottom/top/'
reject all/net.xml 's/unconnected-(J4-Pad1)/bias_good_j16/'
./audit verify
echo 'U527 checked 336 front, eight back, 1063 pins and IPC-D-356. Fifteen controls rejected.'
(
    cd all
    cp "$board/controller.kicad_dru" "$board/expanded" "$board/original.pro" "$board/fp-lib-table" .
    cp -R "$board/libs" .
    cp "$here/corrected.sha256" saved.sha256
    shasum -a256 --quiet -c saved.sha256 "$here/sidecars.sha256"
    sh "$here/../j4split/drc.sh" >combined.log || { tail -10 combined.log;exit 1; }
    sed 's/^U506 /U528 /' combined.log
)
identity
echo 'U528 verified the corrected trial fields in nine DRC runs. Manufacturing held.'
: "${parent:?export the verified U357 directory}"
sh "$here/../j16gap/check.sh" "$root" "$scratch/all"
if test -n "${RFQ03_CONTROLLER_REVIEW:-}";then
    sh "$here/review.sh" "$root" "$parent" "$scratch/all" "$RFQ03_CONTROLLER_REVIEW"
else
    sh "$here/review.sh" "$root" "$parent" "$scratch/all"
fi
