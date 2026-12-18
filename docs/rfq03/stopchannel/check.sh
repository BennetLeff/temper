#!/bin/sh
# Temporary, disconnected model only. Never uses a device or a physical port.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
verify() {
    (cd "$root"; shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../interface/inputs.sha256" "$here/sources.sha256")
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
}
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
verify
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
base="$root/worktrees/ctrl-c51/zapote"
ui="$base/ui-board/pcb/ui"
controller="$base/controller/evidence/c53-order/standard-vias/board/controller"
cli=${KICAD_CLI:-kicad-cli}
py=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test "$("$cli" version)" = 10.0.4
# The U34 two-board transport names its first XML file section.xml.
cp "$ui.kicad_sch" .
cp "$controller.kicad_sch" .
for board in ui controller;do
    target=$board
    if test "$board" = ui; then target=section;fi
    "$cli" sch export netlist --format kicadxml -o "$target.xml" "$board.kicad_sch" >cli.log 2>&1 || { cat cli.log >&2;exit 1; }
done
# The exporter also accepts BOM rows. This check uses schematic/PCB pairs
# only. Check the quote's switch identifiers separately.
printf '%s\n' 'Designator,Comment,LCSC Part #' >bom.csv
"$py" -IB "$here/../interface/export.py" "$ui.kicad_pcb" "$controller.kicad_pcb" >pins.tsv 2>pcbnew.log || { cat pcbnew.log >&2;exit 1; }
quote="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
unzip -p "$quote" requirements.tsv >quote.tsv
cmp quote.tsv "$here/../parts/requirements.tsv"
grep -Fq 'ui	C225074	C&K	Y31B11117FPLFS	KSC321GLFS	SW1,SW2,SW3' quote.tsv
rustc --edition 2021 -Dwarnings "$here/channel.rs" -o channel
./channel
cmp contacts.tsv "$here/contacts.tsv"
mv pins.tsv original
for mutation in '/^section	pcb	U1	11	/s/GP1_BTN_STOP/other/' '/^section	sch	SW2	1	/d' '/^controller	pcb	J7	1	/s/V5_UI/stop/' '/^controller	sch	U20	6	/d';do
    sed "$mutation" original >pins.tsv
    if ./channel >out 2>err;then echo "Accepted $mutation";exit 1;fi
    grep -q 'panicked' err
done
rustc --edition 2021 -Dwarnings "$here/trial.rs" -o trial
ngspice -n -b "$here/line.cir" >spice.log
ngspice -n -b "$here/pulse.cir" >pulse.log
./trial >results.txt
cmp "$here/results.txt" results.txt
cat results.txt
mv spice.log original
for key in r p o s x;do
    sed "s/^v(a$key) = .*/v(a$key) = 1.0/" original >spice.log
    if ./trial >out 2>err;then echo "Accepted altered voltage";exit 1;fi
    grep -Fq "SPICE $key " err
done
cp original spice.log
mv pulse.log transient
sed 's/^short_10a .*$/short_10a = 1.0/' transient >pulse.log
if ./trial >out 2>err; then echo 'Accepted altered transient';exit 1;fi
grep -Fq 'pulse short_10a mismatch' err
verify
echo 'U468 verified independent Stop veto, four line states and reset interlocks. Model only.'
