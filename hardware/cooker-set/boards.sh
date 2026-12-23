#!/bin/sh
# Rebuild the one power board from source, check it and write its order files. About 3 minutes. Run: sh boards.sh FOLDER
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd)
app=/Applications/KiCad/KiCad.app/Contents
py=$app/Frameworks/Python.framework/Versions/Current/bin/python3
cli=$app/MacOS/kicad-cli
mkdir -p "$1"
o=$(cd "$1" && pwd)
sh "$here/power-s59/build.sh" "$o"
mkdir -p "$o/gerbers" "$o/fab"
"$cli" pcb drc --severity-all --all-track-errors --schematic-parity --format json -o "$o/drc.json" "$o/board/section.kicad_pcb" > "$o/drc.log" 2>&1 & r=$!
"$cli" pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts,In1.Cu,In2.Cu --output "$o/gerbers/" "$o/board/section.kicad_pcb" > /dev/null 2>&1
"$cli" pcb export drill --excellon-separate-th --output "$o/gerbers/" "$o/board/section.kicad_pcb" > /dev/null 2>&1
(cd "$o/gerbers" && rm -f ../fab/gerbers.zip && zip -qX ../fab/gerbers.zip ./*)
"$py" -B "$here/power-s59/fab.py" "$here/power-s58/fab" "$o/board/section.kicad_pcb" "$o/fab" 2> /dev/null
wait $r
jq -er 'if ([.violations[]|select(.severity!="warning")]|length)==0 and .unconnected_items==[] and .schematic_parity==[]
  then "PASS design rules: \(.violations|length) warnings" else error("design rules") end' "$o/drc.json"
