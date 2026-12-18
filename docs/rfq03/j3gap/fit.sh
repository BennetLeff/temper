#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$1
: "${src:?}" "${kpy:?}"
rot="$here/../rotation"
base="$here/../anglefit"
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
test -f .scratch && test -f balanced/.scratch || exit 1
(cd "$body"; shasum -a256 --quiet -c SHA256SUMS)
mkdir -p fit/ready/layout
LC_ALL=en_US.UTF-8 "$kpy" -IB "$rot/anchors.py" >fit/anchors 2>read.log || { tail read.log; exit 1; }
cp -R "$src/board" fit/ready/
cp -R "$root/worktrees/ctrl-c51/zapote/controller/layout/models3d" fit/ready/layout/
cp balanced/controller.kicad_pcb fit/ready/board/
cd fit
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o trial.step ready/board/controller.kicad_pcb >export.log 2>&1 || { tail export.log;exit 1; }
if grep -q 'Could not add 3D model' export.log; then tail export.log; exit 1; fi
sed -e '/^    let mut results/,$d' \
    -e '/^    let mut bodies/a\
    let mut widths = Vec::new();
' -e '/^        let radius/a\
        widths.push((x - l).max(r - x) + GUARD);
' "$rot/bound.rs" >run.rs
{
    cat "$here/witness.rs"
    sed -e '1,/^fn cover_all/{ /^fn cover_all/!d; }' \
        -e 's/for a in .*/for (a, floor) in [(0.0_f64, 1.21), (0.250, 1.209000), (0.327, 1.201000)] {/' \
        -e '/^        let floor = /d' "$base/study.rs"
} >>run.rs
rustc --edition 2021 -Dwarnings run.rs -o solve
./solve "$py" -IB "$rot/step.py" "$body" trial.step >budget.tsv
cat budget.tsv
