#!/bin/sh
# About 3 minutes, nearly all of it KiCad's rule check on the power board.
# Rebuild both cooker boards from source, check them and write their order files. Run: sh boards.sh FOLDER
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd)
app=/Applications/KiCad/KiCad.app/Contents
py=$app/Frameworks/Python.framework/Versions/Current/bin/python3
cli=$app/MacOS/kicad-cli
mkdir -p "$1"
o=$(cd "$1" && pwd)
sh "$here/power-s58/build.sh" "$o/power" &
a=$!
mkdir -p "$o/cap/board"
"$py" -B "$here/capacitor-board/make.py" "$o/cap/board/capacitor.kicad_pcb" 2> "$o/cap/make.err" || { cat "$o/cap/make.err" >&2; exit 1; }
wait $a
fab() { # folder board layers
  mkdir -p "$o/$1/gerbers" "$o/$1/fab"
  "$cli" pcb export gerbers --layers "$3" --output "$o/$1/gerbers/" "$o/$1/board/$2.kicad_pcb" > /dev/null 2>&1
  "$cli" pcb export drill --excellon-separate-th --output "$o/$1/gerbers/" "$o/$1/board/$2.kicad_pcb" > /dev/null 2>&1
  (cd "$o/$1/gerbers" && rm -f ../fab/gerbers.zip && zip -qX ../fab/gerbers.zip ./*)
}
rules() { # folder board
  "$cli" pcb drc --severity-all --all-track-errors $3 --format json -o "$o/$1/drc.json" "$o/$1/board/$2.kicad_pcb" > "$o/$1/drc.log" 2>&1
  jq -er --arg b "$2" 'if ([.violations[]|select(.severity!="warning")]|length)==0 and .unconnected_items==[] and .schematic_parity==[]
    then "PASS design rules \($b): \(.violations|length) warnings" else error("design rules \($b)") end' "$o/$1/drc.json"
}
rules power section --schematic-parity & r1=$!
rules cap capacitor "" & r2=$!
outer=F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts
fab power section "$outer,In1.Cu,In2.Cu"
fab cap capacitor "$outer"
python3 -I "$here/power-s58/fab.py" "$here/power-s57/fab" "$o/power/fab"
printf '%s\n' 'Comment,Designator,Footprint,LCSC Part #,Manufacturer Part Number,Mount,Assembly' \
  'B32643H8104J000,"C1,C2,C3,C4,C5,C6,C7,C8,C9,C10,C11,C12,C13,C14,C15",Bank_Film_DualPitch_P22.5_P27.5_Radial,,B32643H8104J000,THT,JLC hand-solders in the 22.5 mm holes; Global Sourcing' \
  '7466004R,"J1,J2",Wuerth_REDCUBE-SMT_WP-SMBU_7466004R,C6708126,7466004R,SMD,Global Sourcing' \
  'RC1206FR-07220KL,"R1,R2",R_1206_3216Metric,C130275,RC1206FR-07220KL,SMD,JLC' > "$o/cap/fab/bom.csv"
"$py" -B - "$o/cap/board/capacitor.kicad_pcb" "$o/cap/fab/cpl.csv" 2> /dev/null <<'P'
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1])
with open(sys.argv[2], "w") as f:
    f.write("Designator,Mid X,Mid Y,Layer,Rotation,Mount\n")
    for q in sorted(b.GetFootprints(), key=lambda q: (q.GetReference()[0], int(q.GetReference()[1:]))):
        r = q.GetReference()
        if r[0] == "H": continue
        x = q.GetPosition().x / 1e6 + (11.25 if r[0] == "C" else 0)   # capacitors: middle of the 22.5 mm pair
        f.write(f"{r},{x:.3f}mm,{-q.GetPosition().y / 1e6:.3f}mm,Top,{q.GetOrientationDegrees():.0f},{'THT' if r[0] == 'C' else 'SMD'}\n")
P
wait $r1
wait $r2
