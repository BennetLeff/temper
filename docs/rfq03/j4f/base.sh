#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src="$1/hardware/native21-stage15b"
mkdir "$2"
cd "$2"
cp -R "$src"/candidate-libs .
cp "$src"/section.kicad_dru "$src"/section.kicad_sch "$src"/section.kicad_pcb "$src"/section.kicad_pro "$src"/native21.kicad_sym "$src"/fp-lib-table "$src"/sym-lib-table .
patch -s -p1 -F0 -i "$here/../native/stage15b-study.patch"
patch -s -p1 -F0 -i "$here/../native/u26.patch"
echo '736ebc49e1ecaf15918fd1531eec3325682eeed7b086842d1c2e4759478d6ee4  section.kicad_pcb' | shasum -a256 --quiet -c -
cp "${KICAD10_FOOTPRINT_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints}"/Package_SO.pretty/SSOP-8_2.95x2.8mm_P0.65mm.kicad_mod candidate-libs/Package_SO.pretty/
echo '8b77f3d670a43e2ddda2c7ac3dc5b3cb8b4511e0ba48bd68220a59679cf2344c  candidate-libs/Package_SO.pretty/SSOP-8_2.95x2.8mm_P0.65mm.kicad_mod' | shasum -a256 --quiet -c -
sed 's/NATIVE-21 REV A  2026-10/J4-F  DO NOT BUILD/' section.kicad_pcb > study
mv study section.kicad_pcb
grep -Fq 'J4-F  DO NOT BUILD' section.kicad_pcb
