#!/bin/sh
# Regression success requires the incompatible original pair.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root with the original worktrees required}" && pwd)
cd "$here"
shasum -a 256 --quiet -c inputs.sha256
shasum -a 256 --quiet -c outputs.sha256
verify() {
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a 256 --quiet -c "$here/../originals.sha256"
        shasum -a 256 --quiet -c "$here/source.sha256"
        shasum -a 256 --quiet -c "$here/../interface/inputs.sha256"
    )
}
verify
power="$root/hardware/native21-stage15b"
controller="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board"
archive="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
cli=${KICAD_CLI:-kicad-cli}
py=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test "$("$cli" version)" = 10.0.4
grep -Fq 'BIAS_GOOD = bias_ok AND PERMIT' ../../../firmware/README.md
grep -Fq 'good and the heartbeat runs' ../../../firmware/README.md
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
for base in "$power/section" "$controller/controller"; do
    name=$(basename "$base")
    cp "$base.kicad_sch" .
    "$cli" sch export netlist --format kicadxml -o "$name.xml" "$name.kicad_sch" 2>"$name.log" || { cat "$name.log" >&2; exit 1; }
done
unzip -p "$archive" r8/REVIEW-bom.csv >bom.csv
"$py" -IB "$here/../interface/export.py" "$power/section.kicad_pcb" "$controller/controller.kicad_pcb" >pins.tsv 2>pcbnew.log || { cat pcbnew.log >&2; exit 1; }
rustc --edition 2021 -Dwarnings "$here/../interface/compare.rs" -o compare
./compare --expect-conflict
cmp "$here/../interface/endpoints.tsv" endpoints.tsv
rustc --edition 2021 -Dwarnings "$here/check.rs" -o check
./check >results.txt
cmp "$here/results.txt" results.txt
cmp "$here/cases.tsv" cases.tsv
verify
cat results.txt
echo 'U440 verified no complete passive J4 remap and rejected unqualified feedback.'
