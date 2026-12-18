#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test -f .scratch && test -f balanced/.scratch && test -f trial.step || exit 1
identity(){
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    (cd balanced; shasum -a 256 --quiet -c saved.sha256)
    shasum -a 256 --quiet -c "$here/../backvias/geometry.sha256"
    (cd "$here/../backvias"; shasum -a 256 --quiet -c cad.sha256)
    cmp balanced/controller.kicad_pcb cad/board/controller.kicad_pcb
    cmp bodies.tsv "$here/../backvias/bodies.tsv"
    cmp diagonal.tsv "$here/../backvias/diagonal.tsv"
    echo '34d14d3c970112c0fd4d637a78a7e8fe3b3d07242aabc640256b269b7c9810e4  adapters/items.py' | shasum -a 256 --quiet -c -
    (cd "$body"; shasum -a 256 --quiet -c SHA256SUMS)
}
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/anchors.py" >"$work/anchors" 2>"$work/read.log" || { cat "$work/read.log"; exit 1; }
rustc --edition 2021 -Dwarnings "$here/bound.rs" -o "$work/bound"
board=$PWD/trial.step
(cd "$work"; ./bound "$py" -IB "$here/step.py" "$body" "$board" >budget.tsv)
identity
for out in pivots.tsv witnesses.tsv coverage.tsv budget.tsv;do
    cmp "$work/$out" "$here/$out"
done
echo 'Verified 44 clearance relationships per angular range and four failing translation controls.'
