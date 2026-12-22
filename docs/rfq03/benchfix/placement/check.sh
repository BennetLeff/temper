#!/bin/sh
# Bench 1 placement file against JLCPCB's land records, for both choices of U71 and buffer. Needs KiCad 10, rustc, unzip.
set -eu
here=$(cd "$(dirname "$0")" && pwd -P); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
unzip -q "$here/../copper/Temper-Bench1-Copper-Study-HOLD.zip" -d "$t/s"; unzip -q "$here/../copper/Temper-Bench1-Copper-Fix-HOLD.zip" -d "$t/f"
b=$t/s/Temper-Bench1-Copper-Study/section.kicad_pcb
[ "$(shasum -a 256 "$b" | cut -c1-64)" = 523c889b217e64c5969d6c678a1298a3dfc98f462c4508a49d6701ea63e4a503 ] || { echo "FAIL wrong board"; exit 1; }
"$K" -IB "$here/pads.py" "$b" "$t/pads.json" 2>/dev/null
rustc --edition 2021 -O "$here/../sourcing/override.rs" -o "$t/override"
for v in "dwer dbvt" "q1 dbvr"; do
    set -- $v
    "$t/override" apply --bom "$t/f/assembly/Candidate-BOM.csv" --cpl "$t/f/assembly/Candidate-CPL.csv" --choose "u71=$1" --choose "buffer=$2" --choose gate=crcw1 --out-bom "$t/$1.bom" --out-cpl "$t/$1.cpl" >/dev/null
    printf '%s, %s: ' "$1" "$2"; python3 -I "$here/check.py" "$t/pads.json" "$t/$1.bom" "$t/$1.cpl" "$here/jlc-lands.json"
done
# Each of these must be caught.
for v in "U71 0" "U15 180" "D14 180" "C126 180" "U26 90" "Q1 0" "R5 0"; do
    set -- $v
    awk -F, -v OFS=, -v d="$1" -v a="$2" '$1==d{$5=a}1' "$t/dwer.cpl" >"$t/x.cpl"
    if python3 -I "$here/check.py" "$t/pads.json" "$t/dwer.bom" "$t/x.cpl" "$here/jlc-lands.json" >"$t/out"; then echo "FAIL $1 at $2 not caught"; exit 1; fi
    grep -q "^FAIL $1 " "$t/out" && echo "PASS catches $1 turned to $2"
done
echo "placement checks passed"
