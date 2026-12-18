#!/bin/sh
# Called from connectors/check.sh in its private CAD workspace.
set -eu
cov=$(cd "$(dirname "$0")" && pwd)
root=${1:?Temper root}
ctrl="$root/worktrees/ctrl-c51/zapote"
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
mfg="$ps/validation-results/08-manufacturing-package/native-21"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
: "${py:?}" "${step:?}"
test -f .scratch
export ctrl
sh "$cov/export.sh"
"$kpy" -IB "$cov/boards.py" "$ctrl/controller/evidence/c53-order/standard-vias/board/controller.kicad_pcb" \
    "$ctrl/ui-board/pcb/ui.kicad_pcb" "$ctrl/ui-board/pcb/tab.kicad_pcb" section.kicad_pcb \
    "$root/hardware/native21-stage15b/section.kicad_pcb" > boards.json 2> read.log || { tail -10 read.log; exit 1; }
"$py" -IB "$cov/geometry.py" "$mfg/owner-items/order" "$step" "$root/output/temper-manufacturing-r43"
cmp registered.json "$cov/registered.json"
cmp fit.json "$cov/fit.json"
"$py" -IB "$cov/inventory.py" "$ps" "$cov/.." "$root/output/temper-manufacturing-r43" coverage.tsv
cmp coverage.tsv "$cov/coverage.tsv"
echo 'Fresh R8 geometry and coverage inventory reproduced. Fit remains on hold.'
