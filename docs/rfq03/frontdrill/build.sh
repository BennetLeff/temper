#!/bin/sh
set -eu
parent=$(cd "$1" && pwd)
work=$PWD
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$2" && pwd)
(cd "$parent";shasum -a256 --quiet -c "$here/parent.sha256")
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
cp -R "$parent/tools" "$parent/layout" "$parent/check-board.sh" "$parent/preparation" "$parent/adapters" .
mkdir home docs cache temp evidence balanced
case "${3:?profile}" in moves|retained) cp "$here/$3.tsv" moves.tsv;; *) exit 1;; esac
touch .scratch
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
export KICAD_CONFIG_HOME="$work/preparation" variant=balanced
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
cd balanced
cp -R "$src/board/." .
cp "$parent/balanced/controller.kicad_pcb" .
touch .scratch
jq -r '.net_settings.netclass_patterns[]|select(.netclass=="Thermal")|.pattern' controller.kicad_pro | cmp - "$here/thermal.txt"
run "$here/edit.py"
shasum -a256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
# shellcheck disable=SC1091
. ../check-board.sh
