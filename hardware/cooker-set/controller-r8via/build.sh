#!/bin/sh
# Rebuild R2 from R1 into FOLDER/board. Run: sh build.sh FOLDER      Then check and order files: sh build.sh --all FOLDER
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1 FONTCONFIG_FILE=/dev/null
all=; [ "$1" = --all ] && { all=1; shift; }
here=$(cd "$(dirname "$0")" && pwd)
app=/Applications/KiCad/KiCad.app/Contents
py=$app/Frameworks/Python.framework/Versions/Current/bin/python3
cli=$app/MacOS/kicad-cli
mkdir -p "$1"; o=$(cd "$1" && pwd)
rm -rf "$o/board"; cp -R "$here/r1" "$o/board"
(cd "$o/board" && "$py" -B "$here/edit.py" 2> "$o/edit.err") || { grep -v -i "fontconfig\|memory leak\|stdpbase" "$o/edit.err" >&2; exit 1; }
rm -f "$o/board/"*.lck "$o/board/"*.kicad_prl
[ -n "$all" ] || exit 0
"$cli" pcb drc --severity-all --all-track-errors --schematic-parity --format json -o "$o/drc.json" "$o/board/controller.kicad_pcb" > /dev/null 2>&1
"$cli" sch erc --severity-all --format json -o "$o/erc.json" "$o/board/controller.kicad_sch" > /dev/null 2>&1
jq -er 'if .violations==[] and .unconnected_items==[] and .schematic_parity==[] then "PASS design rules, nothing unconnected, board equals schematic"
  else error("design rules: \(.violations|length), unconnected \(.unconnected_items|length), parity \(.schematic_parity|length)") end' "$o/drc.json"
jq -er 'if ([.sheets[].violations[]|select(.severity=="error")]|length)==0 then "PASS schematic: no error" else error("schematic") end' "$o/erc.json"
mkdir -p "$o/fab"
SILK=--subtract-soldermask sh "$here/../power-s59/plot.sh" "$o/board/controller.kicad_pcb" "$o/fab/REVIEW-gerbers.zip"
"$py" -B "$here/fab.py" "$here/r1fab" "$o/board/controller.kicad_pcb" "$o/fab" 2> /dev/null
"$cli" pcb export pdf --layers F.Fab,F.Silkscreen,Edge.Cuts --exclude-value --black-and-white --mode-single -o "$o/fab/REVIEW-assembly.pdf" "$o/board/controller.kicad_pcb" > /dev/null 2>&1
echo "wrote $o/fab"
