#!/bin/sh
# Probe rightward moves on the checked U184 export at its original Y.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
rot="$here/../rotation"
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
test -f .scratch && test -f balanced/.scratch || exit 1
cmp ../angular/balanced/controller.kicad_pcb ../angular/overlay/cad/ready/board/controller.kicad_pcb
mkdir right
cd right
cp ../../angular/poses/trial/anchors .
cp "$rot/step.py" .
patch -s -p1 -F0 -i "$here/adapter.patch"
sed '/^    let mut results/,$d' "$rot/bound.rs" >run.rs
cat >>run.rs <<'RUST'
    alternate(&mut rd, &bodies);
    drop(rd);
    assert!(child.wait().unwrap().success());
}
RUST
cat "$here/alternate.rs" >>run.rs
rustc --edition 2021 -Dwarnings run.rs -o run
./run "$py" -IB step.py "$body" ../../angular/overlay/cad/reverse.step >limit.tsv
cmp pivots.tsv "$here/../anglefit/pivots.tsv"
