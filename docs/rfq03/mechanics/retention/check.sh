#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
mech=$(cd "$here/.." && pwd)
root=$(cd "${1:?Give the original Temper root}" && pwd)
ui="$root/worktrees/ctrl-c51/zapote/ui-board"
ord="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
(
  cd "$root"
  make hardware-baseline-check
  sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
  shasum -a 256 --quiet -c "$mech/inputs.sha256"
  shasum -a 256 --quiet -c "$here/drawing.sha256"
)
(cd "$ord"; shasum -a 256 --quiet -c "$ui/evidence/rfq03-fit/parent.sha256")
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cd "$stage"
py=${OCP_PY:-$root/output/temper-airflow-r1/.venv/bin/python}
"$py" -IB "$mech/candidate.py" "$root" > cad.txt
cmp "$mech/cad.txt" cad.txt
"$py" -IB "$mech/envelope/guard.py" "$root" > measured.txt
cmp "$mech/envelope/measurements.txt" measured.txt
"$py" -IB "$here/key.py" "$root" > key.txt
unzip -p "$ord/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip" ui/REVIEW-ui.zip > ui.zip
unzip -q ui.zip
cp "$ord/body-rfq03/bodies.tsv" .
sed '/^fn main()/,$d' "$ui/evidence/rfq03-fit/fit.rs" > study.rs
cat "$here/accept.rs" >> study.rs
rustc --edition 2021 -Dwarnings study.rs -o study
./study > results.txt
cmp "$here/results.txt" results.txt
cmp "$here/key.txt" key.txt
cat results.txt
for key in center over north spine; do
    sed "s/^${key} .*/${key} 0.000000 0.000000/" "$here/key.txt" > key.txt
    if ./study > fail.log 2>&1; then exit 1; fi
    grep -Fq "measurement $key" fail.log
done
echo 'Rejected four corrupt slot, overtravel, support and spine records.'

"$py" -IB "$here/key.py" "$root" e6e > key.txt
cmp "$here/wide.txt" key.txt
./study e6e > wide-results.txt
cmp "$here/wide-results.txt" wide-results.txt
cat wide-results.txt
for key in pitch_min pitch_max skew delta; do
    sed "s/^${key} .*/${key} 0.001000 0.000000/" "$here/wide.txt" > key.txt
    if ./study e6e > fail.log 2>&1; then exit 1; fi
    grep -Fq "$key" fail.log
done
echo 'E6e STEP matches regenerated volume. Rejected four altered insertion and geometry comparisons.'
