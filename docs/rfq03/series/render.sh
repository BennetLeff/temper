#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
test -f .series-scratch && test ! -e section.kicad_pcb || exit 1
at=${KICAD10_FOOTPRINT_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints}
while read -r hash file; do
    mkdir -p "candidate-libs/${file%/*}"
    cp "$at/$file" "candidate-libs/$file"
done <"$here/footprints.sha256"
(cd candidate-libs && shasum -a256 --quiet -c "$here/footprints.sha256")
python3 -IB "$here/schematic.py"
