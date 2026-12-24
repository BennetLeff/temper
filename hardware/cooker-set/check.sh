#!/bin/sh
# Recheck the locked board set. Writes only to a temporary folder.
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
app=/Applications/KiCad/KiCad.app/Contents
py=$app/Frameworks/Python.framework/Versions/Current/bin/python3
cli=$app/MacOS/kicad-cli
test "$("$cli" version)" = 10.0.4
t=$(mktemp -d)
trap 'kill $(jobs -p) 2>/dev/null || :; wait; rm -rf "$t"' EXIT
shasum -a 256 --quiet -c SHA256SUMS
find power-s57 power-s58/board power-s58/fab power-s59/board power-s59/fab controller-r8via panel -type f ! -name .DS_Store ! -name '*.kicad_prl' | sort > "$t/have"
awk '{print $2}' SHA256SUMS | grep '/' | sort > "$t/want"
cmp "$t/have" "$t/want"
echo "PASS files"

# The slow design-rule runs start first and are read at the end.
cp -R power-s59/board "$t/one"
cp -R controller-r8via/board "$t/controller"
cp -R panel/board "$t/ui"
cp -R panel/board "$t/tab"
for b in one controller ui tab; do
  (cd "$t/$b" && "$cli" pcb drc --severity-all --all-track-errors --schematic-parity --format json -o "$t/$b.json" "$([ $b = one ] && echo section || echo $b).kicad_pcb" > "$t/$b.log" 2>&1) &
done

# So does the rebuild of s59. KiCad's fill draws the corners of the k1_coil pour in one of two ways, about one build in five the rarer one: up to three tries.
mkdir "$t/rebuilt"
(for n in 1 2 3; do
  sh power-s59/build.sh "$t/rebuilt" > /dev/null || exit 1
  same=1; for f in kicad_pcb kicad_sch kicad_dru; do cmp -s "$t/rebuilt/board/section.$f" power-s59/board/section.$f || same=0; done
  [ $same = 1 ] && { echo yes > "$t/rebuild.ok"; exit 0; }
done) &

ctl=controller-r8via/board/controller.kicad_pcb
"$py" -B harness.py --s57 power-s59/board/section.kicad_pcb --c53 $ctl --ui panel/board/ui.kicad_pcb \
  --tab panel/board/tab.kicad_pcb --out "$t/harness.json" > "$t/harness" 2>&1 || { cat "$t/harness"; exit 1; }
grep -E '^(PASS|ALL PASS)' "$t/harness"
pins() { "$py" -B pins.py $ctl ../../firmware/components/hal/include/controller_pins.h "$app/SharedSupport/symbols" "$@" 2> "$t/pins.err" || { [ $# -gt 0 ] || cat "$t/pins.err" >&2; return 1; }; }
pins
if pins --break > "$t/broken"; then echo "pins.py missed a swapped pair"; exit 1; fi
grep -q 'PWM_HA_MCU = 5' "$t/broken"
s57=power-s59/board/section.kicad_pcb
analog() { "$py" -B analog.py $ctl $s57 ../../firmware "$@" 2> "$t/analog.err" || { [ $# -gt 0 ] || cat "$t/analog.err" >&2; return 1; }; }
analog
if analog --break > "$t/broken"; then echo "analog.py missed the old coil input"; exit 1; fi
grep -q 'COIL pull-up' "$t/broken"
bench() { "$py" -B bench.py $s57 ../../firmware/components/power/BENCH-S57.md "$@" 2> "$t/bench.err" || { [ $# -gt 0 ] || cat "$t/bench.err" >&2; return 1; }; }
bench
if bench --break > "$t/broken"; then echo "bench.py missed a wrong net"; exit 1; fi
grep -q 'C6.1' "$t/broken"
"$py" -B lands/check.py $s57 > "$t/lands" 2> /dev/null || { cat "$t/lands"; exit 1; }
if "$py" -B lands/check.py power-s57/board/section.kicad_pcb > "$t/broken" 2> /dev/null; then echo "lands/check.py missed s57's wrong L1"; exit 1; fi
grep -q 'MISFIT.*L1' "$t/broken"
echo "PASS every part's pads against its maker's drawing"
(cd enclosure && "$py" -B layout.py > "$t/box" 2> /dev/null) || { grep FAIL "$t/box"; exit 1; }
echo "PASS box layout"
cad="$HOME/.local/share/temper/cadenv/bin/python"
if [ -x "$cad" ]; then
  "$cad" -B enclosure/cut.py --check > "$t/cut" || { grep FAIL "$t/cut"; exit 1; }
  if "$cad" -B enclosure/cut.py --break > /dev/null; then echo "cut.py missed a moved hole"; exit 1; fi
  echo "PASS box cutting files"
  "$cad" -B enclosure/deck_load.py 15 > /dev/null && "$cad" -B enclosure/deck_load.py 50 > "$t/deck" || { cat "$t/deck"; exit 1; }
  echo "PASS deck under a heavy pot"
  "$cad" -B enclosure/machined.py --check
  mkdir "$t/machined" && cp enclosure/step/machined.json "$t/machined"                  # no STEP files there: must fail
  if "$cad" -B enclosure/machined.py --check "$t/machined" > /dev/null; then echo "machined.py missed the missing files"; exit 1; fi
  ("$cad" -B enclosure/box.py --check > "$t/solid" 2>&1 && echo yes > "$t/solid.ok") &
  ("$cad" -B sensor-c1/c1.py --check > "$t/c1" 2>&1 && ! "$cad" -B sensor-c1/c1.py --break > /dev/null 2>&1 && echo yes > "$t/c1.ok") &
  ("$cad" -B enclosure/corners.py > "$t/corners" 2>&1 && cmp -s "$t/corners" enclosure/corners.txt && echo yes > "$t/corners.ok") &
  (if "$cad" -B enclosure/box.py --break > "$t/solid.break" 2>&1; then exit 1; fi; grep -q "^  .*cradle.* share" "$t/solid.break" && echo yes > "$t/solid.break.ok") &
else echo "SKIPPED box cutting files: no $cad"; fi
python3 -I inrush.py | cmp - inrush.txt
echo "PASS plug-in surge calculation"
values() { awk '$1==88 && $2=="7+7" && $4==30 {f=($9>=90 && $12>=95 && $15>=95)} END {exit !f}' "$@"; }
python3 -I tank/start_peak.py > "$t/start" && cmp -s "$t/start" tank/start_peak.txt || { echo "FAIL tank/start_peak.txt: aluminium pan at START"; exit 1; }
python3 tank/ten_minutes.py > "$t/ten" && cmp -s "$t/ten" tank/ten_minutes.txt || { echo "FAIL tank/ten_minutes.txt: 1800 W for ten minutes"; exit 1; }
python3 -I tank/trip_shot.py > "$t/shot" && cmp -s "$t/shot" tank/trip_shot.txt || { echo "FAIL tank/trip_shot.txt: the trip test"; exit 1; }
if python3 -I tank/trip_shot.py --break > /dev/null; then echo "trip_shot.py missed too small a coil"; exit 1; fi
values tank/values_1800.txt || { echo "FAIL tank/values_1800.txt: the chosen coil and capacitors"; exit 1; }
if sed '/^  88 7+7 0.350  30/s/ 98 %/ 80 %/' tank/values_1800.txt | values; then echo "the values check missed a bad row"; exit 1; fi
python3 -B one-board/cooling.py | cmp - one-board/cooling.txt
echo "PASS one-board values on file, cooling estimate"
one=power-s59/board/section.kicad_pcb
circuit() { "$py" -B power-s59/circuit.py $one "$@" 2> /dev/null; }
circuit | cmp - power-s59/circuit.txt
if circuit --break > "$t/broken"; then echo "circuit.py missed a wrong net"; exit 1; fi
grep -q 'FAIL soft start.*K1.4' "$t/broken" && grep -q 'FAIL burden' "$t/broken"
"$py" -B lands/check.py --bom power-s59/fab/bom-jlcpcb-order.csv $one > "$t/lands" 2> /dev/null || { cat "$t/lands"; exit 1; }
"$py" -B power-s59/copper.py --dump $one "$t/copper.json" 2> /dev/null
python3 -B power-s59/copper.py "$t/copper.json" | cmp - power-s59/copper.txt
mkdir "$t/fab"
"$py" -B power-s59/fab.py power-s58/fab $one "$t/fab" > /dev/null 2>&1
for f in bom cpl; do cmp "$t/fab/$f-jlcpcb-order.csv" power-s59/fab/$f-jlcpcb-order.csv; done
echo "PASS one power board s59: circuit, pads, copper heat, order files"
cooker() { "$py" -B bench-cooker/check_cooker.py "$@" 2> "$t/cooker.err" || { [ $# -gt 0 ] || cat "$t/cooker.err" >&2; return 1; }; }
cooker > "$t/cooker"
cmp "$t/cooker" bench-cooker/summary.txt
if cooker --break > "$t/broken"; then echo "check_cooker.py missed a reversed plug"; exit 1; fi
for m in 'controller J13 is' 'power J16 has no row' 'controller J4 lead .* is short' 'F1A is placed'; do
  grep -q "$m" "$t/broken" || { echo "check_cooker.py did not report: $m"; exit 1; }
done
python3 -I bench-cooker/factory_br1.py | cmp - bench-cooker/br1.txt
python3 -I bench-cooker/fan_chain.py > "$t/fan" || { cat "$t/fan"; exit 1; }
if python3 -I bench-cooker/fan_chain.py --break > /dev/null; then echo "fan_chain.py missed a wrong resistor"; exit 1; fi
echo "PASS middle fan's stop detector"
sink=../../zapote/power-stage-120v/validation-results/11-candidates/bench-sink-r1
python3 -I $sink/scripts/shim_select.py $sink/example-gaps.csv > /dev/null
grep -v Q3 $sink/example-gaps.csv > "$t/gaps.csv"
if python3 -I $sink/scripts/shim_select.py "$t/gaps.csv" > /dev/null; then echo "shim_select.py took an incomplete set"; exit 1; fi
echo "PASS transistor shims: all five readings or none"
python3 -I test_bringup.py
python3 -I send.py --check
if python3 -I send.py --break > /dev/null; then echo "send.py missed a spoiled file"; exit 1; fi
echo "PASS bench cooker wiring and parts totals"

wait
[ -f "$t/rebuild.ok" ] || { echo "FAIL s59 does not rebuild to the locked board"; exit 1; }
echo "PASS s59 rebuilds to the locked board"
if [ -x "$cad" ]; then
  [ -f "$t/solid.ok" ] || { grep -v ^PASS "$t/solid"; exit 1; }
  [ -f "$t/corners.ok" ] || { echo "FAIL enclosure/corners.txt: cooling with several things wrong"; exit 1; }
  [ -f "$t/solid.break.ok" ] || { echo "box.py missed a moved part"; exit 1; }
  [ -f "$t/c1.ok" ] || { grep -v ^PASS "$t/c1"; exit 1; }
  echo "PASS sprung sensor C1 fits the box, and a lowered one is caught"
  echo "PASS box in 3D: every part placed, none overlap, the top lifts off"
fi
for b in one controller ui tab; do
  jq -er --arg b "$b" 'if ([.violations[]|select(.severity!="warning")]|length)==0 and .unconnected_items==[] and .schematic_parity==[]
    then "PASS design rules \($b): \(.violations|length) warnings" else error("design rules \($b)") end' "$t/$b.json"
done

grep -q "1800 W\*\* from the wall" REQUIREMENTS.md && grep -q "1200 W or more with every" REQUIREMENTS.md || { echo "FAIL REQUIREMENTS.md: H1 or H2 was changed"; exit 1; }
echo "requirements (REQUIREMENTS.md):"; sed -n 's/^| \(H[0-9]\) | \(.*\) | .* | \(.*\) |$/  \1 \2: \3/p' REQUIREMENTS.md | tr -d '*'
