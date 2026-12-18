#!/bin/sh
# Entirely offline. Only private copies receive the candidate patches.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
ctrl="$root/worktrees/ctrl-c51/zapote/controller"
fw="$root/worktrees/fw-unified/firmware"
rfq="$ctrl/evidence/c53-order/standard-vias/board"
model=
test "$#" = 1 || test "$#" = 2
if test "$#" = 2;then model=$(cd "$2" && pwd);fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
identity(){
    (cd "$root"
     awk -F '\t' '$1=="board"||$1=="input"{print $3"  "$2;n++} END{if(n!=69)exit 1}' hardware/CURRENT.tsv >"$work/inputs"
     shasum -a256 --quiet -c "$work/inputs" "$here/../originals.sha256"
     echo '9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94  hardware/native21-stage15b/section.kicad_pcb'|shasum -a256 --quiet -c -)
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$ctrl";shasum -a256 --quiet -c "$here/controller.sha256")
    (cd "$fw";shasum -a256 --quiet -c "$here/firmware.sha256")
    if test -n "$model";then (cd "$model";shasum -a256 --quiet -c "$here/../sourceboard/trial.sha256");fi
}
identity
cd "$work"
mkdir -p tools evidence/c53-order components/hal/include config cache docs
export KICAD_CONFIG_HOME="$work/config" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
cp "$ctrl/evidence/c53-order/FIRST-LOT.md" evidence/c53-order/
cp "$ctrl/tools/verify_controller.py" "$ctrl/tools/netlist.py" tools/
cp "$fw/components/hal/include/controller_pins.h" components/hal/include/
patch -s -p1 -F0 -i "$here/controller_pins.h.patch"
patch -s -p1 -F0 -i "$here/verify_controller.py.patch"
patch -s -p1 -F0 -i "$here/revision.patch"
shasum -a256 --quiet -c "$here/trial.sha256"
python3 -IB "$here/fixture.py" "$ctrl" "$fw"
test "$(kicad-cli version)" = 10.0.4
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
board(){
    mkdir "$1"
    (
        cd "$1"
        cp "$2/controller.kicad_pcb" "$2/controller.kicad_sch" "$rfq/controller.kicad_pro" .
        kicad-cli sch export netlist --format kicadxml -o fresh.xml controller.kicad_sch >xml.log 2>&1 || { tail -8 xml.log;exit 1; }
        LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/physical.py" "$1"
    )
}
board r8 "$rfq"
if test -n "$model";then board compiled "$model";fi
identity
echo 'U588 verified the J11 fixture map and comment-only firmware correction. No device or manufacturing release.'
