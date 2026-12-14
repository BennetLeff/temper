#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=${1:-$(cd "$here/../../../../../.." && pwd)}
(cd "$root"; make hardware-baseline-check; sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb; shasum -a 256 --quiet -c "$here/../inputs.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
py=${OCP_PY:-$root/output/temper-airflow-r1/.venv/bin/python}
"$py" -IB "$here/../candidate.py" "$root" > cad.txt
cmp "$here/../cad.txt" cad.txt
"$py" -IB "$here/guard.py" "$root" > measured.txt
cat measured.txt
rustc --edition 2021 -Dwarnings "$here/accept.rs" -o accept
./accept
cmp measured.txt "$here/measurements.txt"
for key in b_guard c_web c_neg c_pos; do
    sed "s/^${key} .*/${key} 0.000000 0.001000/" "$here/measurements.txt" > measured.txt
    if ./accept >fault.log 2>&1; then exit 1; fi
    grep -Fq "clearance $key" fault.log
done
echo 'Rejected loss of aperture, foot web and both bearing clearances.'
