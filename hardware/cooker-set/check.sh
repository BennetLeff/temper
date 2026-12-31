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
find power-s57 power-s58/board power-s58/fab power-s59/board power-s59/fab power-s59/models3d controller-r8via panel -type f ! -name .DS_Store ! -name '*.kicad_prl' | sort > "$t/have"
awk '{print $2}' SHA256SUMS | grep '/' | sort > "$t/want"
cmp "$t/have" "$t/want"
for b in power-s59/board/section controller-r8via/board/controller panel/board/ui panel/board/tab; do grep -q "$(shasum -a 256 "$b.kicad_pcb" | cut -c1-16)" README.md || { echo "FAIL README.md: its table has another $b"; exit 1; }; done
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
pins() { "$py" -B pins.py $ctl ../../firmware/components/hal/include/controller_pins.h "$app/SharedSupport/symbols" --ui panel/board/ui.kicad_pcb ../../firmware/main/platform/ui_board_map.h "$@" 2> "$t/pins.err" || { [ $# -gt 0 ] || cat "$t/pins.err" >&2; return 1; }; }
pins
if pins --break > "$t/broken"; then echo "pins.py missed a swapped pair"; exit 1; fi
grep -q 'PWM_HA_MCU = 5' "$t/broken" && grep -q 'panel GP2 BTN_STOP' "$t/broken"
s57=power-s59/board/section.kicad_pcb
analog() { "$py" -B analog.py $ctl $s57 ../../firmware "$@" 2> "$t/analog.err" || { [ $# -gt 0 ] || cat "$t/analog.err" >&2; return 1; }; }
analog
if analog --break > "$t/broken"; then echo "analog.py missed the old coil input"; exit 1; fi
grep -q 'COIL pull-up' "$t/broken"
bench() { "$py" -B bench.py $s57 ../../firmware/components/power/BENCH-S57.md "$@" 2> "$t/bench.err" || { [ $# -gt 0 ] || cat "$t/bench.err" >&2; return 1; }; }
bench
if bench --break > "$t/broken"; then echo "bench.py missed a wrong net"; exit 1; fi
grep -q 'C6.1' "$t/broken" && grep -q 'edge test, D9.1' "$t/broken"
"$py" -B lands/check.py $s57 > "$t/lands" 2> /dev/null || { cat "$t/lands"; exit 1; }
if "$py" -B lands/check.py power-s57/board/section.kicad_pcb > "$t/broken" 2> /dev/null; then echo "lands/check.py missed s57's wrong L1"; exit 1; fi
grep -q 'MISFIT.*L1' "$t/broken"
echo "PASS every part's pads against its maker's drawing"
(cd enclosure && "$py" -B layout.py > "$t/box" 2> /dev/null) || { grep FAIL "$t/box"; exit 1; }
echo "PASS box layout, but for the limits known to be missed:"
grep "^NOT MET" "$t/box" || echo "none"
cad="$HOME/.local/share/temper/cadenv/bin/python"
if [ -x "$cad" ]; then
  "$cad" -B enclosure/cut.py --check > "$t/cut" || { grep FAIL "$t/cut"; exit 1; }
  if "$cad" -B enclosure/cut.py --break > /dev/null; then echo "cut.py missed a moved hole"; exit 1; fi
  echo "PASS box cutting files"
  "$cad" -B enclosure/drops.py > "$t/drops" && cmp "$t/drops" enclosure/drops.txt || { echo "FAIL enclosure/drops.txt: drops through the vanes"; exit 1; }
  python3 -B enclosure/spill.py > "$t/spill" && cmp "$t/spill" enclosure/spill.txt || { grep FAIL "$t/spill"; exit 1; }
  spilt() { if python3 -B enclosure/spill.py --break "$1" > "$t/spill.$1"; then return 1; fi; grep -q "^FAIL.*$2" "$t/spill.$1"; }
  spilt rail "1.0 deg every way.*above the mains inlet" && spilt joints "rail's joint" && spilt drains "straight into the tray" && spilt blocked "the same with the drain at" && spilt outlet "under the base" && spilt buttons "on its switch" && spilt sill "any one blocked" && spilt trough "trough over the inlet" && spilt vanes "before the right fan" && spilt fence "fences round" || { echo "spill.py missed a planted fault"; exit 1; }
  echo "PASS spilled water stays out, on paper"
  "$cad" -B enclosure/deck_load.py foam > "$t/deck" && "$cad" -B enclosure/deck_load.py 15 > /dev/null && "$cad" -B enclosure/deck_load.py 50 > "$t/deck" || { cat "$t/deck"; exit 1; }
  echo "PASS deck under a heavy pot"
  "$cad" -B heat-1800/section.py > "$t/section" && cmp "$t/section" heat-1800/section.txt || { echo "FAIL heat-1800/section.txt: what a soldered copper bar takes over"; exit 1; }
  "$cad" -B enclosure/machined.py --check
  mkdir "$t/machined" && cp enclosure/step/machined.json "$t/machined"                  # no STEP files there: must fail
  if "$cad" -B enclosure/machined.py --check "$t/machined" > /dev/null; then echo "machined.py missed the missing files"; exit 1; fi
  ("$cad" -B enclosure/box.py --check > "$t/solid" 2>&1 && echo yes > "$t/solid.ok") &
  ("$cad" -B enclosure/wet.py > "$t/wet" 2>&1 && "$cad" -B enclosure/wet.py --prove > "$t/wet.break" 2>&1 && echo yes > "$t/wet.ok") &
  ("$cad" -B pan-sensor/check.py --check > "$t/s1" 2>&1 && ! "$cad" -B pan-sensor/check.py --break 1,7,8,11,14,17,18 > "$t/s1.break" 2>&1 && grep -q "^FAIL.*in jet_plate" "$t/s1.break" && grep -q "^FAIL drain.*head_PEEK" "$t/s1.break" && grep -q "^FAIL bare joints of the Pt100" "$t/s1.break" && grep -q "^FAIL head goes into the shell.*it goes in at" "$t/s1.break" && grep -q "^FAIL rim bead, glass 4.0: 0.10 from the glass" "$t/s1.break" && grep -q "^FAIL cap form: collar.s bore ends -2.00 below" "$t/s1.break" && grep -q "^FAIL push guide.*meets ring_RTV106" "$t/s1.break" && echo yes > "$t/s1.ok") &
  ("$cad" -B enclosure/board.py > "$t/board" 2>&1 && cmp -s "$t/board" enclosure/board.txt && echo yes > "$t/board.ok") &
  ("$cad" -B enclosure/corners.py > "$t/corners" 2>&1 && cmp -s "$t/corners" enclosure/corners.txt && echo yes > "$t/corners.ok") &
  ("$cad" -B enclosure/case_air.py --check > "$t/case_air" 2>&1 && cmp -s "$t/case_air" enclosure/case_air.txt && echo yes > "$t/case_air.ok") &
  ("$cad" -B heat-1800/cures.py > "$t/cures" 2>&1 && cmp -s "$t/cures" heat-1800/cures.txt && echo yes > "$t/cures.ok") &
  ("$cad" -B heat-1800/places.py > "$t/places" 2>&1 && cmp -s "$t/places" heat-1800/places.txt && echo yes > "$t/places.ok") &
  ("$cad" -B enclosure/bead_place.py > "$t/bead" 2>&1 && cmp -s "$t/bead" enclosure/bead_place.txt && echo yes > "$t/bead.ok") &
  ("$cad" -B power-s59/damper.py > "$t/damper" 2>&1 && cmp -s "$t/damper" power-s59/damper.txt && echo yes > "$t/damper.ok") &
  (if "$cad" -B enclosure/box.py --break > "$t/solid.break" 2>&1; then exit 1; fi; grep -q "^  .*cradle.* share" "$t/solid.break" && echo yes > "$t/solid.break.ok") &
else echo "SKIPPED box cutting files: no $cad"; fi
python3 -I inrush.py | cmp - inrush.txt
echo "PASS plug-in surge calculation"
values() { awk '$1==88 && $2=="7+7" && $4==30 {f=($9>=90 && $12>=95 && $15>=95)} END {exit !f}' "$@"; }
python3 -I tank/start_peak.py > "$t/start" && cmp -s "$t/start" tank/start_peak.txt || { echo "FAIL tank/start_peak.txt: aluminium pan at START"; exit 1; }
python3 tank/ten_minutes.py > "$t/ten" && cmp -s "$t/ten" tank/ten_minutes.txt || { echo "FAIL tank/ten_minutes.txt: 1800 W for ten minutes"; exit 1; }
python3 -I tank/wall_wave.py > "$t/wave" && cmp -s "$t/wave" tank/wall_wave.txt || { echo "FAIL tank/wall_wave.txt: the wall current's true rms"; exit 1; }
if python3 -I tank/wall_wave.py --break > /dev/null; then echo "wall_wave.py missed an uncorrected input filter"; exit 1; fi
python3 -I tank/trip_shot.py > "$t/shot" && cmp -s "$t/shot" tank/trip_shot.txt || { echo "FAIL tank/trip_shot.txt: the trip test"; exit 1; }
if python3 -I tank/trip_shot.py --break > /dev/null; then echo "trip_shot.py missed too small a coil"; exit 1; fi
python3 -I tank/edge_shot.py > "$t/edge" && cmp -s "$t/edge" tank/edge_shot.txt || { echo "FAIL tank/edge_shot.txt: single pulses"; exit 1; }
if python3 -I tank/edge_shot.py --break > /dev/null; then echo "edge_shot.py missed the trip test's coil at 170 V"; exit 1; fi
python3 -I tank/edge_pulse.py > "$t/pulse" && cmp -s "$t/pulse" tank/edge_pulse.txt || { echo "FAIL tank/edge_pulse.txt: hard pulses of bench-edge"; exit 1; }
if python3 -I tank/edge_pulse.py --break > /dev/null; then echo "edge_pulse.py missed Q2's pulses sent to Q3"; exit 1; fi
python3 -I tank/bus_caps.py > "$t/bus" && cmp -s "$t/bus" tank/bus_caps.txt || { echo "FAIL tank/bus_caps.txt: C5 and C6"; exit 1; }
if python3 -I tank/bus_caps.py --break > /dev/null; then echo "bus_caps.py missed a missing capacitor"; exit 1; fi
values tank/values_1800.txt || { echo "FAIL tank/values_1800.txt: the chosen coil and capacitors"; exit 1; }
if sed '/^  88 7+7 0.350  30/s/ 98 %/ 80 %/' tank/values_1800.txt | values; then echo "the values check missed a bad row"; exit 1; fi
python3 -B one-board/cooling.py | cmp - one-board/cooling.txt
echo "PASS one-board values on file, cooling estimate"
one=power-s59/board/section.kicad_pcb
circuit() { "$py" -B power-s59/circuit.py $one "$@" 2> /dev/null; }
circuit | cmp - power-s59/circuit.txt
if circuit --break > "$t/broken"; then echo "circuit.py missed a wrong net"; exit 1; fi
grep -q 'FAIL soft start.*K1.4' "$t/broken" && grep -q 'FAIL burden' "$t/broken"
grep -q 'FAIL ordered empty.*C55 is in the BOM; C56 is in the CPL; C62 is not marked on the board; C63 is not marked in the schematic' "$t/broken" || { echo "circuit.py missed a gate capacitor put back"; exit 1; }
grep -q 'FAIL Q6: .*and PMEG6030EP,115' "$t/broken" || { echo "circuit.py missed a 60 V diode at a gate"; exit 1; }
"$py" -B lands/check.py --bom power-s59/fab/bom-jlcpcb-order.csv $one > "$t/lands" 2> /dev/null || { cat "$t/lands"; exit 1; }
print() { "$py" -B power-s59/print_check.py $one "$@" 2> /dev/null; }
print
if print --break > "$t/broken"; then echo "print_check.py missed print under a copper bar"; exit 1; fi
grep -q 'TEMPER POWER.*W28' "$t/broken" && grep -q 'DANGER.*W21' "$t/broken"
"$py" -B power-s59/copper.py --dump $one "$t/copper.json" 2> /dev/null
python3 -B power-s59/copper.py "$t/copper.json" | cmp - power-s59/copper.txt
python3 -B power-s59/copper.py --bars "$t/copper.json" | cmp - power-s59/bars.txt
python3 -B power-s59/copper.py --map "$t/copper.json" "$t/map.npz" $one                        # the heat map that enclosure/board.py uses is this board's
same_map() { python3 -I -c 'import sys, numpy as np; a, b = map(np.load, sys.argv[1:3]); sys.exit(sorted(a) != sorted(b) or any(not (np.array_equal(a[k], b[k]) if a[k].dtype.kind in "Ub" else np.allclose(a[k], b[k], rtol=1e-3, atol=1e-7)) for k in a))' "$1" "$2"; }
same_map "$t/map.npz" enclosure/board_heat.npz || { echo "FAIL enclosure/board_heat.npz is not from this board"; exit 1; }
python3 -I -c 'import sys, numpy as np; a = dict(np.load(sys.argv[1])); a["w_contact"] = a["w_contact"] * 1.01; np.savez(sys.argv[2], **a)' "$t/map.npz" "$t/map2.npz"
if same_map "$t/map2.npz" enclosure/board_heat.npz; then echo "the heat map check missed 1 % more heat"; exit 1; fi
mkdir "$t/fab"
"$py" -B power-s59/fab.py power-s58/fab $one "$t/fab" > /dev/null 2>&1
for f in bom cpl; do cmp "$t/fab/$f-jlcpcb-order.csv" power-s59/fab/$f-jlcpcb-order.csv; done
sh power-s59/plot.sh --check $one power-s59/fab/gerbers.zip || { echo "FAIL power-s59/fab/gerbers.zip is not from this board: run plot.sh"; exit 1; }
for b in controller-r8via/board/controller=controller-r8via/fab/REVIEW-gerbers panel/board/ui=panel/fab/ui/REVIEW-ui panel/board/tab=panel/fab/tab/REVIEW-tab; do
  SILK=--subtract-soldermask sh power-s59/plot.sh --check "${b%%=*}.kicad_pcb" "${b#*=}.zip" || { echo "FAIL ${b#*=}.zip is not from its board"; exit 1; }
done
if sh power-s59/plot.sh --check power-s58/board/section.kicad_pcb power-s59/fab/gerbers.zip > /dev/null 2>&1; then echo "plot.sh missed another board's Gerbers"; exit 1; fi
echo "PASS one power board s59: circuit, pads, copper heat, order files, Gerbers"
cooker() { "$py" -B bench-cooker/check_cooker.py "$@" 2> "$t/cooker.err" || { [ $# -gt 0 ] || cat "$t/cooker.err" >&2; return 1; }; }
cooker > "$t/cooker"
cmp "$t/cooker" bench-cooker/summary.txt
if cooker --break > "$t/broken"; then echo "check_cooker.py missed a reversed plug"; exit 1; fi
for m in 'controller J13 is' 'power J16 has no row' 'controller J4 lead .* is short' 'F1A is placed' 'J7: mate XHP-12 at one end, XHP-10' 'J9: contact 1 is CS_TMAG_N at one end, GND'; do
  grep -q "$m" "$t/broken" || { echo "check_cooker.py did not report: $m"; exit 1; }
done
python3 -I bench-cooker/factory_br1.py | cmp - bench-cooker/br1.txt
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
  [ -f "$t/wet.ok" ] || { grep -hv ^PASS "$t/wet" "$t/wet.break"; exit 1; }
  echo "PASS the finished parts keep spilled water where spill.py takes it to go"
  [ -f "$t/board.ok" ] || { echo "FAIL enclosure/board.txt: s59's copper in the box's air"; exit 1; }
  [ -f "$t/corners.ok" ] || { echo "FAIL enclosure/corners.txt: cooling with several things wrong"; exit 1; }
  [ -f "$t/case_air.ok" ] || { echo "FAIL enclosure/case_air.txt: what the insides need from a case"; exit 1; }
  [ -f "$t/cures.ok" ] || { echo "FAIL heat-1800/cures.txt: the power board's heat, R3 against R2"; exit 1; }
  [ -f "$t/places.ok" ] || { echo "FAIL heat-1800/places.txt: what the thermocouples should read"; exit 1; }
  [ -f "$t/bead.ok" ] || { echo "FAIL enclosure/bead_place.txt: what the air bead at relay K1 reads"; exit 1; }
  [ -f "$t/damper.ok" ] || { echo "FAIL power-s59/damper.txt: the prepared damper in the box"; exit 1; }
  [ -f "$t/solid.break.ok" ] || { echo "box.py missed a moved part"; exit 1; }
  [ -f "$t/s1.ok" ] || { grep -v ^PASS "$t/s1"; exit 1; }
  echo "PASS sprung sensor S1 fits the box, a lowered one, blocked drains, a turned head, a joint on the cap, a short rim bead and a cap form that lets the disc slip are caught"
  echo "PASS box in 3D: every part placed, none overlap, the top lifts off"
fi
for b in one controller ui tab; do
  python3 -I rules.py $b "$t/$b.json" "$t/$b/$([ $b = one ] && echo section || echo $b).kicad_pcb"
done
if python3 -I rules.py one "$t/one.json" "$t/one/section.kicad_pcb" --break > /dev/null; then echo "rules.py missed a kind of warning at the tool's cap"; exit 1; fi

grep -q "1800 W\*\* from the wall" REQUIREMENTS.md && grep -q "1200 W or more with every" REQUIREMENTS.md || { echo "FAIL REQUIREMENTS.md: H1 or H2 was changed"; exit 1; }
echo "requirements (REQUIREMENTS.md):"; sed -n 's/^| \(H[0-9]\) | \(.*\) | .* | \(.*\) |$/  \1 \2: \3/p' REQUIREMENTS.md | tr -d '*'
