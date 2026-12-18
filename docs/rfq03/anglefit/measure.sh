#!/bin/sh
# Use the two STEP exports from the checked U168 and angular replay.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
rot="$here/../rotation"
body="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test -f .scratch && test -f balanced/.scratch || exit 1
cmp balanced/controller.kicad_pcb overlay/cad/ready/board/controller.kicad_pcb
cmp ../backvias/balanced/controller.kicad_pcb ../backvias/cad/board/controller.kicad_pcb
(cd "$body"; shasum -a 256 --quiet -c SHA256SUMS)
(cd "$rot"; shasum -a 256 --quiet -c results.sha256)
mkdir -p poses/U168 poses/trial
# Use the U177 cover, reader, pivot and radius code verbatim. Also keep
# each box's X extent from the origin for the straight edge calculation.
sed -e '/^    let mut results/,$d' \
    -e '/^    let mut bodies/a\
    let mut widths = Vec::new();
' -e '/^        let radius/a\
        widths.push((x - l).max(r - x) + GUARD);
' "$rot/bound.rs" >poses/run.rs
echo '    study(rd, &bodies, &widths, &mut child); }' >>poses/run.rs
cat "$here/study.rs" >>poses/run.rs
rustc --edition 2021 -Dwarnings poses/run.rs -o poses/run
awk 'NR>1 {printf "%s %.0f %.0f %s\n",$1,$2*1000000,$3*1000000,$4}' "$rot/pivots.tsv" >poses/U168/anchors
LC_ALL=en_US.UTF-8 "$kpy" -IB "$rot/anchors.py" >poses/trial/anchors 2>poses/read.log || { tail poses/read.log;exit 1; }
(cd poses/U168; VARIANT=U168 ../run "$py" -IB "$rot/step.py" "$body" ../../../backvias/trial.step)
cmp poses/U168/pivots.tsv "$rot/pivots.tsv"
(cd poses/trial; VARIANT=trial ../run "$py" -IB "$rot/step.py" "$body" ../../overlay/cad/reverse.step >budget.tsv)
printf 'variant\tpart\tpart_deg\tJ3_deg\tpart_dy_mm\tJ3_dy_mm\tgap_mm\n' >poses/trial/witnesses.tsv
for name in U168 trial;do
    awk -v label="$name" '{print label "\t" $0}' "poses/$name/poses.tsv" >>poses/trial/witnesses.tsv
done
