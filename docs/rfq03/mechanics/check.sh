#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=${1:-$(cd "$here/../../../../.." && pwd)}
(cd "$root" && make hardware-baseline-check && sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb) >&2
ui="$root/worktrees/ctrl-c51/zapote/ui-board"
ord="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
(cd "$root"; shasum -a 256 --quiet -c "$here/inputs.sha256")
(cd "$ord"; shasum -a 256 --quiet -c "$ui/evidence/rfq03-fit/parent.sha256")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
unzip -p "$ord/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip" ui/REVIEW-ui.zip > ui.zip
unzip -q ui.zip
cp "$ord/body-rfq03/bodies.tsv" .
# Reuse the exact pinned CAM readers, replace just the old gauge-specific entry point.
sed '/^fn main()/,$d' "$ui/evidence/rfq03-fit/fit.rs" > study.rs
cat "$here/foot.rs" >> study.rs
rustc --edition 2021 -Dwarnings study.rs -o study
./study > measured.txt
cmp "$here/results.txt" measured.txt
cat measured.txt
case "${2:-}" in
    "") ;;
    --cad)
        "${OCP_PY:-$root/output/temper-airflow-r1/.venv/bin/python}" -IB "$here/candidate.py" "$root" > cad.txt
        cmp "$here/cad.txt" cad.txt
        cat cad.txt ;;
    *) exit 2 ;;
esac
