#!/bin/sh
# Use a fresh copy for each trial. The board and project library carry the
# same nine paste-only pads, with different UUIDs and indentation.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
src="$2/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
work=$PWD
size=$3
test -f "$parent/.scratch"
(cd "$parent";shasum -a256 --quiet -c "$here/parent.sha256")
cp -R "$parent/tools" "$parent/layout" "$parent/check-board.sh" "$parent/preparation" .
mkdir home docs cache temp evidence balanced
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
export KICAD_CONFIG_HOME="$work/preparation" variant=balanced
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
cd balanced
cp -R "$src/board/." .
cp "$parent/balanced/controller.kicad_pcb" .
(cd ..;shasum -a256 --quiet -c "$here/parent.sha256")
case "$size" in 0.9|0.84) width=$size; height=$size;; oblong) width=0.96; height=0.84375;; *) exit 1;; esac
for file in controller.kicad_pcb libs/RF_Module.pretty/ESP32-S3-WROOM-1U.kicad_mod;do
    awk -v w="$width" -v h="$height" '
    /\(footprint "(RF_Module:)?ESP32-S3-WROOM-1U"$/ {inside=1}
    inside && /\(pad "" smd rect$/ {
        print
        if (getline != 1 || $1!="(at" || $2 !~ /^-(2[.]9|1[.]5|0[.]1)(04394)?$/ || $3 !~ /^(-2[.]09|-0[.]69|0[.]71)[)]$/) exit 1
        if ($3=="0.71)") {
            if (!sub(/04394 /," ")) exit 1
            moved++
        }
        print
        if (getline != 1 || !sub(/[(]size 0[.]9 0[.]9[)]/,"(size " w " " h ")")) exit 1
        print
        if (getline != 1 || $1!="(layers" || $2!="\"F.Paste\")") exit 1
        if (++pads==9) inside=0
    }
    {print}
    END {if(moved!=3 || pads!=9)exit 1}' "$file" >tmp
    mv tmp "$file"
done
shasum -a256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
# shellcheck disable=SC1091
. ../check-board.sh
