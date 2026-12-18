#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$root"
make hardware-baseline-check
sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
identity(){
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    shasum -a 256 --quiet -c "$here/inputs.sha256"
}
identity
u=worktrees/ctrl-c51/zapote/ui-board
k=output/temper-knob-contract/wp2/r5.4-cap-only
grep -Fq 'insulating film on the fascia rear over C16' "$u/ORDER.md"
grep -Fq 'TAB_STANDOFF_H, TAB_STANDOFF_TOL = 1.78, 0.10' "$u/tools/floorplan.py"
grep -Fq 'PACKAGE_TOP_ABOVE_PCB = 1.10' "$u/tools/floorplan.py"
grep -Fq 'SOLDER_UNDER_PART_MAX = 0.10' "$u/tools/floorplan.py"
grep -Fq 'C16_H_NOM, C16_H_MAX = 0.80, 0.90' "$u/tools/floorplan.py"
grep -Fq 'Fabory 48020020004' "$k/build/BOM.csv"
grep -Fq 'shaft_r=1.0, tip_chamfer=0.2), so_r=2.5' "$k/src/puck_a54.py"
grep -Fq 'cyl(1.1, w1 - 1, top + 1, x, y)' "$k/src/puck_a54.py"
pdftotext -layout "$k/build/drawing-coupon-5052.pdf" "$tmp/drawing"
grep -Fq "8.4 +0.1/0" "$tmp/drawing"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$tmp" "$kpy" -IB "$here/extract.py" "$u/pcb/tab.kicad_pcb" > "$tmp/front.tsv"
cmp "$here/front.tsv" "$tmp/front.tsv"
# Compile U213's pinned DXF reader verbatim.
export COUPON_READER="$tmp/coupon.rs"
sed -n '/^fn coupon(/,/^}/p' "$here/../tapfit/trial.rs" > "$COUPON_READER"
rustc --edition 2021 -Dwarnings --test "$here/seat.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -Dwarnings "$here/seat.rs" -o "$tmp/check"
"$tmp/check" "$tmp/front.tsv" > "$tmp/results.txt"
diff -u "$here/results.txt" "$tmp/results.txt"
identity
echo 'SEAT_U226_U228_OK E5 geometric trial only, hold remains'
