#!/bin/sh
# Reuse the input checks and disposable registration scene from U79.
set -eu
: "${here:?}" "${scratch:?}" "${candidate:?}"
herefit=$here
homefit=$scratch
# shellcheck disable=SC2016
sed -e 's|^here=.*|here="$herefit/../harness"|' -e 's|^tmp=.*|tmp="$homefit"|' -e '/^trap /d' -e '/^    "\$py" -IB "\$here\/survey.py"/,$d' "$here/../harness/check.sh" >"$scratch/start"
printf '%s\n' 'fi' >>"$scratch/start"
export herefit homefit
sh "$scratch/start" "$1" --full
cd "$scratch"
cp "$candidate" ready/board/controller.kicad_pcb
export KICAD_CONFIG_HOME="$scratch/config"
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}"
test "$(kicad-cli version)" = 10.0.4
kicad-cli pcb export step --no-dnp --user-origin 0x0mm -o joined.step ready/board/controller.kicad_pcb >joined.log 2>&1 || { tail joined.log;exit 1; }
if grep -q 'Could not add 3D model' joined.log;then tail joined.log;exit 1;fi
cmp "$candidate" ready/board/controller.kicad_pcb
