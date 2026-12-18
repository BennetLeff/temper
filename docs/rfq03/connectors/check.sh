#!/bin/sh
# Run in the integration checkout. Only write disposable CAD and KiCad copies.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root with worktrees}" && pwd)
case "${2:-}" in ""|--full|--coverage) ;; *) exit 2 ;; esac
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
m="$ps/validation-plan/enclosure-fit"
mfg="$ps/validation-results/08-manufacturing-package/native-21"
s57="$mfg/board-of-record-s57"
step="$s57/board.step"
r43="$root/output/temper-manufacturing-r43"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
vtk=${VTK_SITE:-"$root/output/thermometer-cradle-concept-r1/.venv/lib/python3.12/site-packages"}
export py vtk here step m
identity() {
    (cd "$root"; make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$ps" && shasum -a256 --quiet -c "$here/power.sha256")
    (cd "$mfg"; shasum -a256 --quiet -c "$here/../integration/orders.sha256"
     cd "$s57" && shasum -a256 --quiet -c SHA256SUMS)
    (cd "$r43" && shasum -a256 --quiet -c "$here/enclosure.sha256")
}
identity
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
export KICAD_CONFIG_HOME="$scratch/config"
mkdir config src inputs inputs/native-21 evidence evidence/ps3
jq -er '.items | select(length==228) | .[] | .sha256+"  "+.file' "$m/r43-catalog-bboxes.json" > steps.sha256
(cd "$r43" && shasum -a256 --quiet -c "$scratch/steps.sha256")
cp -R "$r43/STEP" "$r43/catalog.json" .
cp "$r43/src/"*.py src/
cp "$r43/inputs/native-21/BRINGUP-PROBES.md" inputs/native-21/
cp "$r43/evidence/ps3/"*.py evidence/ps3/
shasum -a256 --quiet -c steps.sha256
touch .scratch
cp "$s57/section.kicad_pcb" .
patch -s -p1 -F0 -i "$here/../routing/wider.patch"
patch -s -p1 -F0 -i "$mfg/owner-items/order/pilot-r5/legend/reference-only.patch"
echo '4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b  section.kicad_pcb' | shasum -a256 --quiet -c -
for src in "$s57" .; do
    "$kpy" -IB "$here/pads.py" "$src/section.kicad_pcb" pads 2>pins.log || { cat pins.log; exit 1; }
    if test "$src" = .; then cmp pads prior; else cp pads prior; fi
done
rustc --edition 2021 -Dwarnings "$here/width.rs" -o width
./width pads
reject() {
    sed "$1" pads > bad
    if cmp -s bad pads || ./width bad > error.log 2>&1; then exit 1; fi
}
reject '/^J11/s/262540000/266500000/'
reject '/^J11/s/blw_lr/blw_l/'
reject '/^J3/s/1700000/1800000/g'
reject '/^J3/s/90\.0/0.0/'
reject '/^F2/s/117600000/117500000/'
echo 'Rejected five changed contact positions, names, holes, orientations and fuse locations.'
"$kpy" -IB "$m/body_collisions.py" --dump-courtyards section.kicad_pcb courtyard.json 2>cad.log
jq -S . courtyard.json > got
jq -S . "$m/native21-courtyards.json" > old
cmp old got
"$py" -IB "$m/board_in_r43.py" "$step" courtyard.json "$m/native21-envelopes.json" \
    "$m/r43-catalog-bboxes.json" . baseline.json --expect "$m/r43-expected-hits.json"
cmp baseline.json "$m/native21-in-r43.json"
if test -n "${2:-}"; then
    sh "$here/solve.sh"
    sh "$here/verify.sh"
    if test "$2" = --coverage; then
        sh "$here/../coverage/measure.sh" "$root"
    fi
else
    patch -s -p1 -F0 -i "$here/guide.patch"
    patch -s -p1 -F0 -i "$here/domain.patch"
    "$py" -IB "$here/assembly.py"
    sh "$here/probe.sh"
    echo 'Quick replay only. Use --full for fresh enclosure wiring and retention results.'
fi
identity
