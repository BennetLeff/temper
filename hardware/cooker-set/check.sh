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
trap 'rm -rf "$t"' EXIT
shasum -a 256 --quiet -c SHA256SUMS
find power-s57 controller-r8via panel -type f ! -name .DS_Store | sort > "$t/have"
awk '{print $2}' SHA256SUMS | grep '/' | sort > "$t/want"
cmp "$t/have" "$t/want"
echo "PASS files"

ctl=controller-r8via/board/controller.kicad_pcb
"$py" -B harness.py --s57 power-s57/board/section.kicad_pcb --c53 $ctl --ui panel/board/ui.kicad_pcb \
  --tab panel/board/tab.kicad_pcb --out "$t/harness.json" > "$t/harness" 2>&1 || { cat "$t/harness"; exit 1; }
grep -E '^(PASS|ALL PASS)' "$t/harness"
pins() { "$py" -B pins.py $ctl ../../firmware/components/hal/include/controller_pins.h "$app/SharedSupport/symbols" "$@" 2> "$t/pins.err" || { [ $# -gt 0 ] || cat "$t/pins.err" >&2; return 1; }; }
pins
if pins --break > "$t/broken"; then echo "pins.py missed a swapped pair"; exit 1; fi
grep -q 'PWM_HA_MCU = 5' "$t/broken"
s57=power-s57/board/section.kicad_pcb
analog() { "$py" -B analog.py $ctl $s57 ../../firmware "$@" 2> "$t/analog.err" || { [ $# -gt 0 ] || cat "$t/analog.err" >&2; return 1; }; }
analog
if analog --break > "$t/broken"; then echo "analog.py missed the old coil input"; exit 1; fi
grep -q 'COIL pull-up' "$t/broken"
bench() { "$py" -B bench.py $s57 ../../firmware/components/power/BENCH-S57.md "$@" 2> "$t/bench.err" || { [ $# -gt 0 ] || cat "$t/bench.err" >&2; return 1; }; }
bench
if bench --break > "$t/broken"; then echo "bench.py missed a wrong net"; exit 1; fi
grep -q 'C6.1' "$t/broken"
python3 -I inrush.py | cmp - inrush.txt
echo "PASS plug-in surge calculation"

cp -R power-s57/board "$t/section"
cp -R controller-r8via/board "$t/controller"
cp -R panel/board "$t/ui"
cp -R panel/board "$t/tab"
for b in section controller ui tab; do
  (cd "$t/$b" && "$cli" pcb drc --severity-all --all-track-errors --schematic-parity --format json -o "$t/$b.json" "$b.kicad_pcb" > "$t/$b.log" 2>&1) &
done
wait
for b in section controller ui tab; do
  jq -er --arg b "$b" 'if ([.violations[]|select(.severity!="warning")]|length)==0 and .unconnected_items==[] and .schematic_parity==[]
    then "PASS design rules \($b): \(.violations|length) warnings" else error("design rules \($b)") end' "$t/$b.json"
done
