#!/bin/sh
# Replay two independent mechanical comparisons. No transformed files leave memory.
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
knob=output/temper-knob-contract/wp2/r5.4-cap-only
ui=worktrees/ctrl-c51/zapote/ui-board
carrier=output/temper-manufacturing-r43
grep -Fq 'ck["tab_holes_wall_ge_2mm"]' "$ui/tools/floorplan.py"
grep -Fq 'TAB_STANDOFF_H, TAB_STANDOFF_TOL = 1.78, 0.10' "$ui/tools/floorplan.py"
grep -Fq 'STEEL_KEEPOUT_R = 25.0' "$ui/tools/floorplan.py"
grep -Fq 'M2.5 non-magnetic standoffs' "$ui/DECISIONS.md"
grep -Fq '1.6 +/- 0.16' "$ui/DECISIONS.md"
grep -Fq 'TAP_REAR: 3 x M2 x 0.4 blind, tap drill D1.6 x 1.02 deep' "$knob/build/coupon-5052-shop.dxf"
grep -Fq 'sensor_tab_screw_+29.5_+0,purchased,Fabory 48020020004' "$knob/parts.csv"
grep -Fq 'L=4.0, head_d=3.8, head_k=1.3, shaft_r=1.0, tip_chamfer=0.2), so_r=2.5' "$knob/src/puck_a54.py"
grep -Fq 'controls_ui_board_M3_screws,controls,purchased,4x ISO 4762 M3x6' "$carrier/BOM.csv"
grep -Fq 'BOSSES = [(-104, 60), (34, 60), (-75, 92), (5, 92)]' "$carrier/src/r33_world.py"
rustc --edition 2021 -Dwarnings --test "$here/fit.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -Dwarnings "$here/fit.rs" -o "$tmp/fit"
"$tmp/fit" >"$tmp/results.txt"
diff -u "$here/results.txt" "$tmp/results.txt"
identity
echo 'Reproduced the H3 pattern conflict, conditional tap trial and H5 bearing screen. Both engineering holds remain.'
