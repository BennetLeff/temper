#!/bin/sh
# Re-runs the margins checks from the tracked IO-Study ZIP. Needs KiCad (its python) and python3 with numpy, scipy, shapely.
# Exit 0 = the statements in README.md (including the known L1 footprint defect) reproduce. About 3 to 4 minutes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../../.." && pwd)
PY=${PYTHON:-python3}
KIPY=${KIPY:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
TMP=$(mktemp -d "${TMPDIR:-/tmp}/margins.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/x" "$TMP/out"
unzip -q "$ROOT/docs/rfq03/benchio/Temper-Bench1-IO-Study.zip" -d "$TMP/x"
PCB=$(find "$TMP/x" -name section.kicad_pcb | head -1)
echo "e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780  $PCB" | shasum -a 256 -c -
G="$TMP/out/geo.json"
"$KIPY" -I -B "$HERE/extract.py" "$PCB" "$G"
"$PY" -I -B "$HERE/acfactor.py"
"$PY" -I -B "$HERE/electrothermal.py" "$G" solve "$TMP/out/maps.npz" 0.25
"$PY" -I -B "$HERE/copper_cases.py" "$G" "$TMP/out/maps.npz"
"$PY" -I -B "$HERE/paths.py" "$G"
"$PY" -I -B "$HERE/gate.py"
"$PY" -I -B "$HERE/margins.py"
"$PY" -I -B "$HERE/mech.py" "$G"
echo "margins check: PASS"
