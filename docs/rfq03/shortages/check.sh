#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
(cd "$root" && make hardware-baseline-check &&
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
ord="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
base="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
(cd "$here" && shasum -a256 --quiet -c sources.sha256)
(cd "$ord/quote-jlc" && echo '8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c  Temper-RFQ03-QUOTE-ONLY.zip' | shasum -a256 --quiet -c -)
(cd "$base" && shasum -a256 --quiet -c "$here/controller.sha256")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
unzip -q "$ord/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
shasum -a256 --quiet -c CONTENTS.sha256
cmp "$base/REVIEW-gerbers.zip" r8/REVIEW-gerbers.zip
cmp "$base/REVIEW-cpl.csv" r8/REVIEW-cpl.csv
unzip -q r8/REVIEW-gerbers.zip 'controller-F_*'
cp "$here"/../parts/u14.tsv "$here"/../parts/u21.tsv "$here"/../availability/balances.tsv "$here"/distributors.tsv "$base"/REVIEW-bom.csv "$base"/board/controller.kicad_pcb .
rustc --edition 2021 -Dwarnings "$here/verify.rs" -o verify
./verify
cmp "$here/contacts.tsv" report.tsv
reject_change() {
    mv "$1" original
    sed "$2" original > "$1"
    if cmp -s original "$1"; then echo "No change for $2" >&2; exit 1; fi
    if ./verify > test.log 2>&1; then echo "Unexpected success for $2" >&2; exit 1; fi
    grep -q panicked test.log
    mv original "$1"
}
reject_change r8/REVIEW-bom.csv 's/TPS3823A-33DBVR/TPS3823-33DBVR/'
reject_change distributors.tsv 's/prefix/exact/'
reject_change distributors.tsv '/505-AD8436ARQZ-R7CT-ND/d'
reject_change controller-F_Cu.gtl 's/%TO.N,dnc2\*/%TO.N,selv_gnd*/'
reject_change controller-F_Paste.gtp 's/X46862500Y-49550000D03/X46862500Y-49549999D03/'
reject_change controller-F_Mask.gts 's/%ADD71RoundRect,0.100000/%ADD71RoundRect,0.110000/'
echo '25 pins across three Gerber layers, two exact order codes, six controls passed.'
