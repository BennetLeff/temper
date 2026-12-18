#!/bin/sh
# Operate on fresh STEP exports and the original footprint origins.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
rot="$here/../rotation"
base="$here/../anglefit"
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test -f .scratch && test -f balanced/.scratch || exit 1
(cd "$body"; shasum -a 256 --quiet -c SHA256SUMS)
(cd "$rot"; shasum -a 256 --quiet -c results.sha256)
(cd "$base"; shasum -a 256 --quiet -c results.sha256)
mkdir -p limits/register limits/rescue
cp "$rot/step.py" limits/
(cd limits; patch -s -p1 -F0 -i "$here/edge.patch")
# Same Rust reader, pivots and interval solver as U180. Only the angles,
# refinement floors and additional edge witnesses change.
sed -e '/^    let mut results/,$d' \
    -e '/^    let mut bodies/a\
    let mut widths = Vec::new();
' -e '/^        let radius/a\
        widths.push((x - l).max(r - x) + GUARD);
' "$rot/bound.rs" >limits/run.rs
{
    echo '    limits(rd, &bodies, &widths, &mut child); }'
    cat "$here/limits.rs"
    sed -e '1,/^fn cover_all/{ /^fn cover_all/!d; }' \
        -e 's/for a in .*/for (a, floor) in [(0.0_f64, 1.209), (0.250, 1.206505), (0.300, 1.202200), (0.320, 1.200070)] {/' \
        -e '/^        let floor = /d' "$base/study.rs"
} >>limits/run.rs
rustc --edition 2021 -Dwarnings limits/run.rs -o limits/run
cp ../register/poses/trial/anchors limits/register/
LC_ALL=en_US.UTF-8 "$kpy" -IB "$rot/anchors.py" >limits/rescue/anchors 2>limits/read.log || { tail limits/read.log;exit 1; }
for variant in register rescue; do
    path="$PWD"
    if test "$variant" = register;then path="$PWD/../register";fi
    cmp "$path/balanced/controller.kicad_pcb" "$path/overlay/cad/ready/board/controller.kicad_pcb"
    (cd "limits/$variant"; CASE=$variant ../run "$py" -IB ../step.py "$body" "$path/overlay/cad/reverse.step" >budget.tsv)
done
cmp limits/register/pivots.tsv "$here/../regfit/pivots.tsv"
