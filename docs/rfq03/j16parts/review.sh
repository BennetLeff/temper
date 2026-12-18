#!/bin/sh
# Regenerate the U531 controller on a new copy and retain it only on explicit request.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original root}" && pwd)
parent=$(cd "${2:?U357 directory}" && pwd)
unit=$(cd "${3:?U528 directory}" && pwd)
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test "$#" = 3 || test "$#" = 4
if test "$#" = 4;then
    case "$4" in /*) test ! -e "$4";;*) exit 2;;esac
fi
identity(){
    (cd "$root";make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c review.sha256)
    (cd "$parent";shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256" "$here/../j4split/fit.sha256")
    (cd "$unit";shasum -a256 --quiet -c "$here/corrected.sha256" "$here/sidecars.sha256")
}
identity
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
mkdir evidence balanced
cp -R "$parent/layout" "$parent/tools" "$parent/adapters" .
cp -R "$parent/preparation" config
export KICAD_CONFIG_HOME="$w/config" KICAD_CACHE_HOME="$w/cache" KICAD_DOCUMENTS_HOME="$w/docs"
test "$(kicad-cli version)" = 10.0.4
cd balanced
cp -R "$unit/libs" "$unit/fp-lib-table" "$unit/controller.kicad_pcb" "$unit/controller.kicad_sch" "$unit/controller.kicad_dru" .
cp "$unit/expanded" controller.kicad_pro
touch .scratch
patch -s -F0 -p1 -i "$here/../j16gap/bend.patch"
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/../j4split/refill.py" >refill.log 2>&1 || { tail -6 refill.log;exit 1; }
if grep -q 'assert .*failed' refill.log; then exit 1;fi
cp "$unit/expanded" controller.kicad_pro
shasum -a256 --quiet -c "$here/../j16gap/trial.sha256"
for check in jlc_dfm_check check_layout; do
    LC_ALL=en_US.UTF-8 "$kpy" -IB "../layout/$check.py" "$PWD/controller.kicad_pcb" >"$check.out" 2>"$check.log" || { tail -6 "$check.log";exit 1; }
done
cmp check_layout.out "$parent/balanced/layout.txt"
jq '.vias=1334 | .tracks=5678' "$parent/balanced/dfm.json" >expected
jq . jlc_dfm_check.out |cmp - expected
jq -e '.status=="PASS" and .failures==[]' jlc_dfm_check.out >/dev/null
jq -e '.status=="PASS" and (.summary|length)==22 and (.summary|all)' ../evidence/layout-check.json >/dev/null
echo '95532136c0b79dfa43aa46b433dad60097d75db145b3b67144f0b98f0e5d924f  ../evidence/layout-check.json' | shasum -a256 --quiet -c -
# Check the exact U528 placements and bare-board netlist after the U531 bend.
kicad-cli pcb export pos --format csv --units mm -o final-pos.csv controller.kicad_pcb >position.log 2>&1
kicad-cli pcb export ipcd356 -o final-pins.net controller.kicad_pcb >ipc.log 2>&1
cmp "$unit/pos.csv" final-pos.csv
cmp "$unit/pins.net" final-pins.net
shasum -a256 --quiet -c "$here/../j16gap/trial.sha256"
identity
if test "$#" = 4;then
    mkdir "$4"
    cp -R controller.kicad_pcb controller.kicad_sch controller.kicad_dru fp-lib-table libs "$4/"
    cp "$unit/expanded" "$4/controller.kicad_pro"
    (cd "$4";shasum -a256 --quiet -c "$here/../j16gap/trial.sha256")
fi
echo 'U531 retained 344 positions and IPC-D-356 with all 22 layout checks and DFM passing. Review only.'
sh "$here/../pinmodel/check.sh" "$root" "$w/balanced"
if test -n "${RFQ03_BIAS_REVIEW:-}";then
    sh "$here/../biasroute/check.sh" "$root" "$w/balanced" "$RFQ03_BIAS_REVIEW"
else
    sh "$here/../biasroute/check.sh" "$root" "$w/balanced"
fi
