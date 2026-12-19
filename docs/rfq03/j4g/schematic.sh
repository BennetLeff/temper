#!/bin/sh
# Consume a reproduced, hash-pinned F build. Only emit a G schematic.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$1" && pwd)
(cd "$src/board" && shasum -a256 --quiet -c "$here/../j4f/board.sha256")
mkdir "$2"
cd "$2"
export KICAD_CONFIG_HOME="$src/settings"
for f in section.kicad_sch section.kicad_pro native21.kicad_sym sym-lib-table fp-lib-table candidate-libs; do
    cp -R "$src/board/$f" .
done
mkdir candidate-libs/TestPoint.pretty
cp "${KICAD10_FOOTPRINT_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints}/TestPoint.pretty/TestPoint_Pad_D1.0mm.kicad_mod" candidate-libs/TestPoint.pretty/
echo '6d602c576b4ab0de29fa4cc096f419a62e828ba45ceee30c1263d86b420b2b12  candidate-libs/TestPoint.pretty/TestPoint_Pad_D1.0mm.kicad_mod' | shasum -a256 --quiet -c -
python3 -IB "$here/schematic.py"
test "$(kicad-cli version)" = 10.0.4
kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >erc.log 2>&1
kicad-cli sch export netlist --format kicadxml -o g.xml section.kicad_sch >xml.log 2>&1
shasum -a256 --quiet -c "$here/schematic.sha256"
# Compare every warning including location and item identity, ignoring report order.
jq -e --slurpfile reference "$here/erc.json" '
    def canonical: del(.date) | .sheets |= map(.violations |= sort_by(.type,.items));
    .kicad_version=="10.0.4" and (canonical==($reference[0]|canonical)) and
    ([.sheets[].violations[]] | length==81 and all(.severity=="warning"))
' erc.json >/dev/null
echo "G schematic matches. ERC has zero errors and the same 81 warnings."
