#!/bin/sh
# Read copies only. Extract the owner's existing centroid routine, never fab.main().
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ctrl="$3/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order"
(cd "$src";shasum -a256 --quiet -c "$here/../fieldcheck/controller.sha256")
(cd "$ctrl";shasum -a256 --quiet -c "$here/owner.sha256")
(cd "$1";shasum -a256 --quiet -c "$here/../rimland/outputs.sha256")
(cd "$2";shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256")
for v in base parent final;do
    case "$v" in
        base) from="$src/standard-vias/board";;
        parent) from="$1/oblong/balanced";;
        final) from="$2/oblong/balanced";;
    esac
    mkdir "$v"
    cp "$from/controller.kicad_pcb" "$from/controller.kicad_pro" "$v/"
    kicad-cli pcb export pos --format csv --units mm -o "$v.csv" "$v/controller.kicad_pcb"
done
{
    echo 'import csv, json, sys, pcbnew'
    echo 'from collections import defaultdict'
    echo 'from pathlib import Path'
    echo 'UNIT=Path(sys.argv[1])'
    sed -n '/^CPL_ROTATION_OFFSET = {/,/^}/p;145,148p' "$ctrl/layout/fab.py"
    echo 'def read(BOARD):'
    sed -n '167,202p' "$ctrl/layout/fab.py"
    cat <<'PY'
    return cpl
for v in ('base', 'parent', 'final'):
    with open(v+'.centres', 'w', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['Designator','Mid X','Mid Y','Layer','Rotation','Mount'])
        writer.writerows(read(v+'/controller.kicad_pcb'))
PY
} >extract.py
kpy=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
LC_ALL=en_US.UTF-8 "$kpy" -IB extract.py "$ctrl"
cmp "$src/standard-vias/REVIEW-cpl.csv" base.centres
cmp parent.csv final.csv
cmp parent.centres final.centres
echo 'U338 reproduced all 343 owner placements and matched U325 to U337.'
