#!/bin/sh
# Offline route variants only. No change to the pinned board or upload files.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root}" && pwd)
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
pkg="$ps/validation-results/08-manufacturing-package/native-21"
order="$pkg/owner-items/order"
board="$pkg/board-of-record-s57"
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
verify() {
    (cd "$ps"; shasum -a 256 --quiet -c "$here/../clearing/inputs.sha256"
     shasum -a 256 --quiet -c "$here/inputs.sha256")
    (cd "$pkg"; shasum -a256 --quiet -c "$order/inputs-s57.sha256")
    (cd "$board"; shasum -a256 --quiet -c SHA256SUMS)
}
verify
test "$(kicad-cli version)" = 10.0.4
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
spy=${TEMPER_SHAPELY_PYTHON:-$root/output/temper-puck-first-principles/.venv/bin/python}
export LEGACY_HARDWARE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
export KICAD_CONFIG_HOME="$work/config"
mkdir -p config/10.0
echo MaximumThreads=1 > config/10.0/kicad_advanced
normalize() {
    sed -e '/^%TF.CreationDate,/d' -e '/^G04 Created by KiCad (PCBNEW 10.0.4) date /d' "$1"
}
unzip -p "$pkg/fab/native-21-gerbers.zip" section-B_Cu.gbl > original.gbl
unzip -p "$pkg/fab/native-21-gerbers.zip" section-B_Mask.gbs > original.gbs
normalize original.gbl > archive.gbl
normalize original.gbs > archive.gbs
for mode in base same wider; do
    mkdir -p "$mode/out"
    (
        cd "$mode"
        cp "$board"/section.kicad_* "$board"/fp-lib-table "$board"/sym-lib-table "$board"/native21.kicad_sym .
        cp -R "$ps/native-21/candidate-libs" .
        shasum -a256 --quiet -c "$order/libs-s57.sha256"
        if test "$mode" != base; then patch -s -F0 -p1 -i "$here/$mode.patch"; fi
        case "$mode" in
            base) sha=609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19 ;;
            same) sha=dc2d45fc7bf4f80d762bebd15e3c6e44bbd2aa64738a392cb052b37e613e3e4a ;;
            wider) sha=a6b621588a6086f8a8891a7698751f949546f15fb732d9d4152e03cbd623d8bc ;;
        esac
        echo "$sha  section.kicad_pcb" | shasum -a256 --quiet -c -
        "$kpy" -IB - > refill.log 2>&1 <<'PY' || { tail -8 refill.log; exit 1; }
from pathlib import Path
import pcbnew

board = pcbnew.LoadBoard(str(Path("section.kicad_pcb").resolve()))
assert len(board.Zones()) == 88
filler = pcbnew.ZONE_FILLER(board)
assert filler.Fill(board.Zones())
assert pcbnew.SaveBoard(str(Path("out/section.kicad_pcb").resolve()), board)
PY
        cmp section.kicad_pcb out/section.kicad_pcb
        "$kpy" -IB "$ps/validation-results/04-board-current-thermal/round4/reextract-b3/extract_geometry.py" \
            "$PWD/section.kicad_pcb" "$PWD/copper.json.gz" > extract.log 2>&1 || { tail -5 extract.log; exit 1; }
        kicad-cli pcb export gerbers --layers B.Cu,B.Mask --output bottom/ section.kicad_pcb > plot.log 2>&1 ||
            { tail -5 plot.log; exit 1; }
        normalize bottom/section-B_Cu.gbl > bottom.gbl
        normalize bottom/section-B_Mask.gbs > bottom.gbs
        cmp ../archive.gbs bottom.gbs
        echo "$sha  section.kicad_pcb" | shasum -a256 --quiet -c -
    )
done
cmp archive.gbl base/bottom.gbl
"$spy" -IB "$here/geometry.py" base same wider > tracks
rustc --edition 2021 -Dwarnings "$here/route.rs" -o route
./route > result
cmp "$here/results.txt" result
cmp "$here/comparison.svg" comparison.svg
cat result
reject() {
    cp "$1" original
    sed "$2" original > "$1"
    if cmp -s "$1" original || ./route > negative.log 2>&1; then exit 1; fi
    grep -Fq "$3" negative.log
    cp original "$1"
}
reject tracks '/^wider 287.98 117.3/s/117.3/117.4/' 'broken chain'
reject tracks '/^same /s/ 1.0 / 0.9 /' 'width or record'
reject tracks '/^wider 285.18/s/ 2.0 / 0.1 /' 'spacing'
reject archive.gbs 's/ADD32R,2.200000/ADD32R,2.700000/' 'R130 mask'
reject wider/bottom.gbl 's/X285180000Y-120100000/X285170000Y-120100000/' 'Gerber strokes'
echo 'Three matching refill round trips. Five altered geometry and plot records rejected.'
verify
