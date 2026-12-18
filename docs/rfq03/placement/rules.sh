#!/bin/sh
# Both copies retain the same board-local datum. This does not test chassis registration.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ctrl="$1/worktrees/ctrl-c51/zapote/controller"
kpy=$2
src="$ctrl/evidence/c53-order/standard-vias"
test -f .scratch
export LC_ALL=en_US.UTF-8
(cd "$ctrl"; shasum -a 256 --quiet -c "$here/rules.sha256")
echo "5ebcbe0d4b54c031b6029fae02029a1a8619c990e8d05ca5fdf7cde3b3ab5ef0  $1/output/temper-sensor-r3/pcb/CHANGE-REQUEST.md" | shasum -a 256 --quiet -c -
mkdir -p rules/layout rules/tools
while read -r _ file; do
    case "$file" in
        layout/*.py|tools/*.py) cp "$ctrl/$file" "rules/$file";;
    esac
done < "$here/rules.sha256"
cd rules
shasum -a 256 ../base/controller.kicad_pcb ../trial/result/controller.kicad_pcb > boards
for job in base trial; do
    board="$PWD/../$job/controller.kicad_pcb"
    if test "$job" = trial;then board="$PWD/../trial/result/controller.kicad_pcb";fi
    "$kpy" -IB layout/check_layout.py "$board" > "$job.txt" 2> "$job.log" || { tail "$job.log"; exit 1; }
    cmp "$job.txt" "$src/evidence/layout.txt"
    jq -e '.status=="PASS" and (.checks|length)==22 and (.checks.rtd_j3_protection.rows|length)==8' evidence/layout-check.json >/dev/null
    jq -S '.checks.rtd_j3_protection.rows' evidence/layout-check.json > "$job.json"
done
jq -nr --slurpfile a base.json --slurpfile b trial.json '
["J3_pin","net","part","original_center_mm","trial_center_mm","original_box_gap_mm","trial_box_gap_mm"],
(range(8) as $i | $a[0][$i] as $x | $b[0][$i] as $y |
 if ($x|del(.centre_mm,.edge_gap_mm)) != ($y|del(.centre_mm,.edge_gap_mm)) then error("J3 part mismatch") else
 [$x.j3_pin,$x.net,$x.part,$x.centre_mm,$y.centre_mm,$x.edge_gap_mm,$y.edge_gap_mm] end) | @tsv' > protection.tsv
cmp protection.tsv "$here/protection.tsv"
"$kpy" -IB layout/jlc_dfm_check.py "$board" > dfm.json 2> dfm.log || { tail dfm.log; exit 1; }
cmp dfm.json "$here/dfm.json"
jq -e '.status=="PASS" and .failures==[] and .plated_pads==55 and .vias==1326 and .tracks==5752' dfm.json >/dev/null
shasum -a 256 --quiet -c boards
echo '22 board checks and local DFM passed. HOLD J3 distances against CR-1.'
