#!/bin/sh
# The expected engineering result is BLOCKED. Regression mode checks that result.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?path to Temper with original worktrees}" && pwd)
shift
case $# in 0) ;; 1) test "$1" = --expect-conflict || exit 2 ;; *) exit 2 ;; esac
(cd "$root" && make hardware-baseline-check && sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
(cd "$root"; shasum -a 256 --quiet -c "$here/inputs.sha256")
pcb="$root/hardware/native21-stage15b/section"
ctrl="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller"
arc="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
cli=${KICAD_CLI:-kicad-cli}
py=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test "$("$cli" version)" = 10.0.4
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
for base in "$pcb" "$ctrl"; do
    name=$(basename "$base")
    cp "$base.kicad_sch" .
    "$cli" sch export netlist --format kicadxml -o "$name.xml" "$name.kicad_sch" 2>"$name.log" || { cat "$name.log" >&2; exit 1; }
done
unzip -p "$arc" r8/REVIEW-bom.csv > bom.csv
"$py" -IB "$here/export.py" "$pcb.kicad_pcb" "$ctrl.kicad_pcb" > pins.tsv 2>pcbnew.log || { cat pcbnew.log >&2; exit 1; }
rustc --edition 2021 -Dwarnings -O "$here/compare.rs" -o compare
status=0
./compare "$@" || status=$?
case "$status" in 0|3) ;; *) exit "$status";; esac
cmp "$here/endpoints.tsv" endpoints.tsv
(cd "$root"; shasum -a 256 --quiet -c "$here/inputs.sha256")
exit "$status"
