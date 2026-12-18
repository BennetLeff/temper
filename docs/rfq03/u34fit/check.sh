#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
(cd "$root" && make hardware-baseline-check &&
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb &&
 shasum -a256 --quiet -c "$here/../originals.sha256")
base="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
quote="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
printf '8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c  %s\n' "$quote" | shasum -a256 --quiet -c -
(cd "$here" && shasum -a256 --quiet -c results.sha256)
(cd "$base" && shasum -a256 --quiet -c "$here/../shortages/controller.sha256")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
unzip -q "$quote"
shasum -a256 --quiet -c CONTENTS.sha256
cmp "$base/REVIEW-gerbers.zip" r8/REVIEW-gerbers.zip
cmp "$base/REVIEW-cpl.csv" r8/REVIEW-cpl.csv
unzip -q r8/REVIEW-gerbers.zip 'controller-F_*' controller-PTH.drl
cp "$base/REVIEW-bom.csv" "$base/board/controller.kicad_pcb" .
rustc --edition 2021 -Dwarnings "$here/audit.rs" -o audit
./audit >contacts.tsv
cmp contacts.tsv "$here/contacts.tsv"
cat contacts.tsv
reject() {
    mv "$1" backup
    sed "$2" backup >"$1"
    if ./audit >bad.tsv 2>failure.log; then
        echo "Unexpected acceptance of $2" >&2
        exit 1
    fi
    grep -Fq "$3" failure.log
    mv backup "$1"
}
reject r8/REVIEW-bom.csv '/,U34,/s/DSER/DSET/' 'TPS389001DSER,U34'
reject r8/REVIEW-cpl.csv '/^U34,/s/Top,0/Top,180/' 'U34,182.000mm'
reject controller.kicad_pcb '/(property "Reference" "U34"/,/(embedded_fonts no)/{
/(pad "6"/d
}' 'pad count'
reject controller-F_Cu.gtl 's/%TO.N,RTD_RAIL_OK\*/%TO.N,v3v3*/' 'Gerber layer 0'
reject controller-F_Paste.gtp 's/X181450000Y-32000000D03/X181449999Y-32000000D03/' 'Gerber layer 1'
reject controller-F_Mask.gts 's/%ADD35RoundRect,0.000000/%ADD35RoundRect,0.050000/' '%ADD35RoundRect'
reject controller-PTH.drl 's/^X182.4Y-31.7$/X182.4Y-31.6/' 'U34.6 via'
echo 'U464 verified six U34 contacts, three Gerber layers, via distances and seven controls. Assembly hold.'
