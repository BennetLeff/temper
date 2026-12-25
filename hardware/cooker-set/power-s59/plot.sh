#!/bin/sh
# Gerbers and drill files from a board. Make them:   sh plot.sh BOARD.kicad_pcb OUT.zip
# Check that a zip is this board's:                  sh plot.sh --check BOARD.kicad_pcb THE.zip
# SILK=--subtract-soldermask cuts the print off the pads in the file itself: the controller, panel and tab were plotted so. The fab does it anyway.
set -eu
check=; [ "$1" = --check ] && { check=1; shift; }
cli=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
export FONTCONFIG_FILE=/dev/null
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
mkdir "$d/new" "$d/old"
layers=F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts,In1.Cu,In2.Cu
grep -q '"In3.Cu"' "$1" && layers=$layers,In3.Cu,In4.Cu
"$cli" pcb export gerbers ${SILK:-} --layers $layers --output "$d/new/" "$1" > "$d/log" 2>&1 &
"$cli" pcb export drill --excellon-separate-th --output "$d/new/" "$1" > "$d/log2" 2>&1 || { cat "$d/log2"; exit 1; }
wait $! || { cat "$d/log"; exit 1; }
if [ -z "$check" ]; then
  rm -f "$2"; out=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); cd "$d/new" && zip -qX "$out" ./*; exit
fi
unzip -q "$2" -d "$d/old"
rm -f "$d"/new/*.gbrjob "$d"/old/*.gbrjob                                   # a summary, not a layer
for f in "$d"/new/* "$d"/old/*; do
  sed -i '' -E '/CreationDate|^G04 Created by|^; DRILL file/d' "$f"          # dates may differ, and .gtl against .gbr
  mv "$f" "${f%.*}"
done
diff -rq "$d/new" "$d/old"
