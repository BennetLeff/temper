#!/bin/sh
# Fabrication and assembly files from the committed board: package.sh OUTDIR. Not an order: see HOLD.txt.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd); out=$1; mkdir -p "$out/gerbers"
app=${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}; py=$app/Frameworks/Python.framework/Versions/Current/bin/python3
kicad-cli pcb export gerbers --no-protel-ext --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts -o "$out/gerbers/" "$here/box.kicad_pcb" >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm -o "$out/gerbers/" "$here/box.kicad_pcb" >/dev/null
python3 -I "$here/lands.py" "$here/bom.csv" "$here/jlc-lands.json" "$app/SharedSupport/footprints" "$out/turns.json" | tail -1
"$py" "$here/layout/cpl.py" "$here/box.kicad_pcb" "$here/bom.csv" "$here/jlc-lands.json" "$out/turns.json" "$out" 2>/dev/null
rm "$out/turns.json"
echo "Not released. Before ordering: look at every part in JLC's placement preview, then get the owner's go-ahead." > "$out/HOLD.txt"
(cd "$out/gerbers" && zip -qX ../gerbers.zip ./*)
