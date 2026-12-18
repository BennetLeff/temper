#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
(cd "$root" && make hardware-baseline-check &&
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order"
quote="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc"
(cd "$here" && shasum -a256 --quiet -c sources.sha256)
(cd "$src" && shasum -a256 --quiet -c "$here/controller.sha256")
(cd "$quote" && echo '8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c  Temper-RFQ03-QUOTE-ONLY.zip' | shasum -a256 --quiet -c -)
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
export KICAD_CONFIG_HOME="$t/config"
if [ "$(kicad-cli version)" != '10.0.4' ]; then echo 'Expected KiCad 10.0.4' >&2; exit 1; fi
unzip -q "$quote/Temper-RFQ03-QUOTE-ONLY.zip"
shasum -a256 --quiet -c CONTENTS.sha256
cmp "$src/standard-vias/REVIEW-cpl.csv" r8/REVIEW-cpl.csv
cp "$src/temperature-r8/evidence/export.csv" "$src/standard-vias/REVIEW-bom.csv" .
mkdir base u21 all
cp "$src/standard-vias/board/controller.kicad_pcb" "$src/standard-vias/board/controller.kicad_sch" base/
rustc --edition 2021 -Dwarnings "$here/audit.rs" -o audit
kicad_export() {
    kicad-cli "$@" 2> export.log || { cat export.log >&2; exit 1; }
}
export_fields() (
    cd "$1"
    cp "$src/standard-vias/board/controller.kicad_pro" .
    fields=Reference,Value,MPN,Footprint,SourceInstance
    kicad_export sch export bom --fields "$fields" --labels "$fields" --exclude-dnp \
        --field-delimiter '|' --string-delimiter '' -o fields.txt controller.kicad_sch
    kicad_export sch export netlist --format kicadxml -o net.xml controller.kicad_sch
    kicad_export pcb export pos --format csv --units mm -o pos.csv controller.kicad_pcb
    kicad_export pcb export ipcd356 -o pins.net controller.kicad_pcb
)
export_fields base
./audit prepare
export_fields u21
export_fields all
./audit verify
reject() {
    mv "$1" original
    sed "$2" original > "$1"
    if cmp -s original "$1"; then echo "Inactive control $2" >&2; exit 1; fi
    if ./audit verify > test.log 2>&1; then echo "Unexpected acceptance $2" >&2; exit 1; fi
    grep -q 'panicked' test.log
    mv original "$1"
}
reject u21/fields.txt 's/TPS3823A-33DBVR/TPS3823-33DBVR/'
reject all/pos.csv 's/TPS3823A-33DBVR/TPS3823A-33DBVRG4/'
reject r8/REVIEW-bom.csv 's/C702191/C7719/'
reject REVIEW-bom.csv 's/C0603C104K5RAC7867/C0603C104K5RACTU/g'
reject all/fields.txt '/^R47|/d'
reject all/fields.txt '/^C21|/p'
reject requirements.tsv 's/0430451600/430451600/'
reject all/net.xml 's/name="IL_WDI"/name="IL_WDI_X"/'
reject u21/pins.net 's/WDT_GOOD/WDT_BAD/'
reject u21/net.xml 's/TPS3823A-33DBVR/TPS3823-33DBVR/g'
reject all/controller.kicad_pcb 's/"TNPW060311K5BEEA"/"RT0603BRD0711K5L"/'
echo '11 negative controls passed. Original metadata remains unsuitable for direct re-export. J4 disconnected. Release held.'
