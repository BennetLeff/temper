#!/bin/sh
# Populate a new scratch unit from the pinned R8 evidence. Never edit the owner.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper checkout}" && pwd)
c="$root/worktrees/ctrl-c51/zapote/controller"
o="$c/evidence/c53-order"
p="$o/temperature-r8"
(cd "$here"; shasum -a256 --quiet -c prepare.sha256)
(cd "$c"; shasum -a256 --quiet -c "$here/inputs.sha256" "$p/src.sha256")
mkdir "${2:?new temporary unit}"
cd "$2"
mkdir -p frozen pcb bom
while read -r _ file; do
    mkdir -p "$(dirname "$file")"
    cp "$c/$file" "$file"
done <"$p/src.sha256"
shasum -a256 --quiet -c "$p/src.sha256"
cp "$c/bom/controller-parts.json" bom/
cp "$o/standard-vias/board/controller.kicad_pcb" pcb/
cp "$p/evidence/compiled.net" frozen/default.net
cp "$p/evidence/components.json" frozen/resolved-components.json
patch -s -F0 -p1 -i "$o/cold-start-review/circuit.patch"
patch -s -F0 -p1 -i "$p/assembly.patch"
python3 -IB layout/build_schematic.py
cmp pcb/controller.kicad_sch "$o/standard-vias/board/controller.kicad_sch"
