#!/bin/sh
# Re-export the studied boards themselves. A successful regression on the
# cleaned stage15b case requires the normal interface checker to exit 3.
set -eu
: "${here:?}" "${ctrl:?}" "${ord:?}" "${mfg:?}" "${kpy:?}"
cd "${tmp:?run check.sh}"
pair=$here/../pairing
iface=$here/../interface
zip=$ord/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip
unzip -p "$zip" r8/REVIEW-bom.csv > bom.csv
unzip -p "$zip" r8/REVIEW-cpl.csv > cpl.csv
cp "$mfg/fab/bom-jlcpcb-order.csv" power-bom.csv
cp "$mfg/fab/cpl-jlcpcb-order.csv" power-cpl.csv
rustc --edition 2021 -Dwarnings -O "$iface/compare.rs" -o compare
rustc --edition 2021 -Dwarnings "$pair/audit.rs" -o audit
netlist() {
    name=$(basename "$1")
    cp "$1.kicad_sch" .
    kicad-cli sch export netlist --format kicadxml -o "$name.xml" "$name.kicad_sch" > export.log 2>&1 ||
        { cat export.log >&2; exit 1; }
}
netlist "$ctrl"
for study in cleaned rebuilt; do
    if test "$study" = cleaned; then original=stage15b; count=1114; else original=section; count=1141; fi
    for version in "$original" "$study"; do
        "$kpy" -IB "$here/board.py" pads "$version/section.kicad_pcb" "$version.pads" > pads.log 2>&1 ||
            { cat pads.log >&2; exit 1; }
    done
    cmp "$original.pads" "$study.pads"
    test "$(awk 'END {print NR}' "$study.pads")" = "$count"
    echo "$study matches $count physical pad records on $original, including values, nets and positions."
    netlist "$study/section"
    "$kpy" -IB "$iface/export.py" "$study/section.kicad_pcb" "$ctrl.kicad_pcb" > pins.tsv 2> export.log ||
        { cat export.log >&2; exit 1; }
    if test "$study" = cleaned; then
        code=0
        ./compare || code=$?
        test "$code" = 3
        cmp "$iface/endpoints.tsv" endpoints.tsv
    else
        python3 -IB "$pair/parts.py" >> pins.tsv
        ./audit
    fi
    cp pins.tsv "$study.tsv"
done
# Cross the actual board exports with the wrong schematic. Also test a
# coherent J4.1 relabel on both sources against the intended pairing.
swap_pcb() {
    awk -F '\t' '$1 == "section" && $2 == "pcb"' "$1.tsv" > pins.tsv
    awk -F '\t' '$1 != "section" || $2 != "pcb"' "$2.tsv" >> pins.tsv
}
swap_pcb cleaned rebuilt
if ./audit > crossed 2>&1; then exit 1; fi
swap_pcb rebuilt cleaned
code=0
./compare > crossed 2>&1 || code=$?
test "$code" = 1
grep -q 'Invalid evidence' crossed
sed '/^section.*J4.1.0430451612/s/bias_good_j4/v15_selv/' rebuilt.tsv > pins.tsv
test "$(diff rebuilt.tsv pins.tsv | grep -c '^> ')" = 2
if ./audit > crossed 2>&1; then exit 1; fi
grep -q 'J4.1' crossed
echo 'Rejected both crossed board/schematic pairs and a matching J4.1 corruption on both sources.'
