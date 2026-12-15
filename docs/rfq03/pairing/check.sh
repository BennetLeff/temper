#!/bin/sh
# Historical comparison only. Keep the current identity test separate.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root with Mac worktrees}" && pwd)
case $# in
  1) set -- ;;
  2) test -f "$2"; set -- "$(cd "$(dirname "$2")" && pwd)/$(basename "$2")" ;;
  *) exit 2 ;;
esac
mfg="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21"
order="$mfg/owner-items/order"
archive="$order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
s57="$mfg/board-of-record-s57"
ctrl="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller"
identity() {
    (cd "$root"; shasum -a256 --quiet -c "$here/inputs.sha256"
     shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
    (cd "$mfg"; shasum -a256 --quiet -c "$order/inputs-s57.sha256")
    (cd "$s57"; shasum -a256 --quiet -c SHA256SUMS)
}
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
test "$(kicad-cli version)" = 10.0.4
for base in "$s57/section" "$ctrl"; do
    name=$(basename "$base")
    cp "$base.kicad_sch" .
    kicad-cli sch export netlist --format kicadxml -o "$name.xml" "$name.kicad_sch"
done
unzip -p "$archive" r8/REVIEW-bom.csv > bom.csv
unzip -p "$archive" r8/REVIEW-cpl.csv > cpl.csv
cp "$mfg/fab/bom-jlcpcb-order.csv" power-bom.csv
cp "$mfg/fab/cpl-jlcpcb-order.csv" power-cpl.csv
py=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
"$py" -IB "$here/../interface/export.py" "$s57/section.kicad_pcb" "$ctrl.kicad_pcb" > good 2> export.log ||
    { cat export.log; exit 1; }
python3 -IB "$here/parts.py" >> good
rustc --edition 2021 -Dwarnings "$here/audit.rs" -o audit
cp good pins.tsv
./audit "$@"
# Run adversarial cases through the identical checker. Several corrupt PCB
# and schematic together so a mere parity check would accept them.
reject() {
    sed "$1" good > pins.tsv
    if cmp -s pins.tsv good || ./audit > rejected 2>&1; then echo "Missed change $1"; exit 1; fi
    grep -Fq "$2" rejected
}
reject '/^section.*R135.1.0603WAF1003T5E/s/permit/v3v3/' 'R135.1 role'
reject '/^section.*R146.2.RC1206FR/s/bias_good_j4/v15_selv/' 'R146.2 role'
reject '/^section.*U40.4.SN74/s/output/input/' 'output'
reject '/^controller.*U4.28.ESP/s/BIAS_GOOD_RB/PERMIT_RB/' 'U4.28 role'
reject '/^controller.bom.R124./s/C98220/C105578/' 'R124 identity'
reject '/^section.cpl.J4./s/Top/Bottom/' 'Bottom'
reject '/^section.cpl.F1./d' 'assertion'
reject '/^section.pcb.J4.1.0430451612/s/bias_good_j4/v15_selv/' 'J4.1'
reject '/^controller.bom.U21./s/TPS3823A/TPS3823/' 'U21 value'
echo 'Rejected nine altered interface, part and placement records.'
reject '/^section.*U14.5.TPS3700/s/hot5/v15_ls/' 'fault pin U14.5'
reject '/^section.*U14.6.TPS3700/s/hot5_uv_raw/selv_gnd/' 'fault pin U14.6'
reject '/^section.*U13.3.SN74/s/ct_oc_pos/selv_gnd/' 'fault pin U13.3'
reject '/^section.*U47.2.SN74/s/bus_fault_flt/selv_gnd/' 'fault pin U47.2'
reject '/^section.pcb.TP6.1./s/hot5/bus_fault_flt/g' 'fault branches on bus_fault_flt'
reject '/^section.bom.C167./s/C14858/C14663/' 'fault part C167'
reject '/^controller.*U20.6.SN74/s/all_good/v3v3/' 'fault pin U20.6'
reject '/^controller.*U9.4.SN74/s/bus_fault/permit/' 'U9.4 role'
reject '/^controller.*U22.1.74HC/s/ocp_healthy/selv_gnd/' 'fault pin U22.1'
reject '/^controller.*R61.1.RC06/s/v3v3/selv_gnd/' 'fault pin R61.1'
reject '/^controller.*U35.2.SN74/s/RTD_RAIL_OK/v3v3/' 'fault pin U35.2'
reject '/^controller.*R65.1.RC06/s/v3v3/selv_gnd/' 'fault pin R65.1'
reject '/^controller.*U8.14.TCA/s/RTD_FAULT_RB/p03/' 'fault pin U8.14'
reject '/^controller.bom.U35./s/C2867613/C840098/' 'fault part U35'
echo 'Rejected fourteen altered protection records.'
reject '/^section.bom.F2./s/C3163739/C1382388/' 'tap part F2'
reject '/^section.*R130.1.AC05/s/blw_l/l_filt/' 'tap series blw_l'
reject '/^section.*J11.2.B2P/s/n_filt/selv_gnd/' 'tap return'
echo 'Rejected three altered blower tap records.'
identity
