#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$here"
mode=${1:---tables}
case "$mode" in
    --tables|--archive|--spice) ;;
    *) echo "Use --tables, --spice or --archive" >&2; exit 2;;
esac
test "$#" -le 1
shasum -a 256 --quiet -c inputs.sha256
if [[ $mode == --archive ]]; then bash ../benchparts/check.sh --archive; fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
unzip -q ../benchparts/Temper-Bench1-Parts-HOLD.zip -d "$tmp/packet"
(cd "$tmp/packet"; shasum -a 256 --quiet -c CONTENTS.sha256)
cp "$tmp"/packet/assembly/{Full-BOM.csv,Full-CPL.csv,Pad-map.csv,Sourcing-8.csv} "$tmp/"
cp ../benchparts/evidence/resolved.tsv evidence/{Stock,Pads,Direct,OtherSuppliers,BufferPads}.tsv open.cir "$tmp/"
rustc --edition 2021 -Dwarnings -O review.rs -o "$tmp/review"
rustc --edition 2021 -Dwarnings -O fault.rs -o "$tmp/fault"
cd "$tmp"
./review
for f in Variants.tsv Pins.tsv Checks.tsv Sourcing.tsv Buffers.tsv; do cmp "$f" "$here/$f"; done
if [[ $mode != --tables ]]; then
    ./fault
    for f in Fault.tsv Fault.svg; do cmp "$f" "$here/$f"; done
    echo 'Seven U16 runs reproduced including passive DC control and time-step check.'
fi
reject() {
    local label=$1 file=$2 change=$3 reason=$4
    cp "$file" before
    sed "$change" before > "$file"
    if cmp -s before "$file"; then echo "No mutation $label"; exit 1; fi
    if ./review >log 2>&1; then echo "Accepted $label"; exit 1; fi
    grep -Fq "$reason" log || { cat log; exit 1; }
    mv before "$file"
    echo "Rejected $label"
}
reject dnp Full-BOM.csv '/^AMC3311DWER,/s/,U71,/,DNP,/' 'required population'
reject unmanaged-Q1 Full-BOM.csv '/^AMC3311DWER,/s/C22441843/C22441844/' 'frozen identity'
reject wrong-CPL Full-CPL.csv '/^U71,/s/Top,180/Top,90/' 'original angle U71'
reject pin7 Pads.tsv '/^C22441844[[:space:]].*[[:space:]]7[[:space:]]HGND/s/HGND/INN/' 'TI pin 7'
reject lost-diagnostic Pad-map.csv '/^TP53,1,/s/obs_diag_n/selv_gnd/' 'fanout obs_diag_n'
reject feedback resolved.tsv '/^R184[[:space:]]/s/1000kohm/100kohm/' 'value R184'
reject wrong-maker Stock.tsv '/C3000595/s/FOJAN/YAGEO/' 'supplier identity C3000595'
reject lost-return Pad-map.csv '/^U3,2,/s/ocp_kelvin_p/n_ls/' 'net ocp_kelvin_p missing U3.2'
reject old-bulk resolved.tsv '/^C127[[:space:]]/s/16SVPK220M/6SVPC220M/' 'device C127'
reject fuse resolved.tsv '/^F1[[:space:]]/s/KLDR025/KLDR015/' 'device F1'
reject retail-pooling Direct.tsv '/^LCSC[[:space:]]C22441843/s/DWER[[:space:]]0/DWER	2000/' 'retail vs third party'
reject wrong-suffix OtherSuppliers.tsv '/^C22441843/s/AMC3311DWER/AMC3311QDWERQ1/' 'exact external listing'
reject too-few OtherSuppliers.tsv '/^C7836/s/11520/10/' 'insufficient external tier'
reject wrong-buffer-maker BufferPads.tsv '/^C2862344/s/Texas Instruments/TECH PUBLIC/' 'buffer maker or MPN'
reject buffer-pin BufferPads.tsv '/^C2862344.*GND/s/GND/VCC/' 'buffer function'
reject stale-buffer-angle Full-CPL.csv '/^U90,/s/Top,270/Top,0/' 'held buffer angle U90'
# Replacing the Q1 land record with the commercial orientation must fail
# even though all names, pins, and the selected package suffix still match.
awk -F '\t' 'BEGIN {OFS=FS} $1=="C22441843"{x[$4]=$6;y[$4]=$7}
    $1=="C22441844"{$6=x[$4];$7=y[$4]} {print}' Pads.tsv > drift
mv drift Pads.tsv
if ./review >log 2>&1; then echo 'Accepted alternate rotation drift'; exit 1; fi
grep -Fq 'orientation C22441844' log
echo "Rejected stale Q1 orientation. $mode passed. No order or power release."
