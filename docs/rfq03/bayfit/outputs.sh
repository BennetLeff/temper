#!/usr/bin/env bash
# Verify the projection and the saved archive against a complete local replay.
set -euo pipefail
h=$(cd "$(dirname "$0")" && pwd -P)
body=${1:?verified body reader path}
O=${2:?OCP interpreter}
test -f .bayfit
(cd Temper-Unified-Study; "$O" -IB "$body/read_step.py" ctrl.step >ctrl.tsv)
rustc -Dwarnings -O --edition 2021 "$h/plot.rs" -o plot
./plot >bay.svg
cmp bay.svg "$h/bay.svg"
bash "$h/pack.sh"
(cd "$h"; shasum -a256 --quiet -c archive.sha256)
mkdir compare
unzip -q "$h/Temper-PWM-Placement-Study.zip" -d compare
(cd compare/Temper-PWM-Placement-Study; shasum -a256 --quiet -c manifest.sha256)
diff -r Temper-PWM-Placement-Study compare/Temper-PWM-Placement-Study
