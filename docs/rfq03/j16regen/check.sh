#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper checkout}" && pwd)
(cd "$root";make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$here/../originals.sha256")
(cd "$here";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sh "$here/build.sh" "$root" "$tmp/unit"
cd "$tmp/unit"
shasum -a256 --quiet -c "$here/outputs.sha256"
reject(){
    cp "$1" saved
    sed "$2" saved >"$1"
    if cmp -s saved "$1" || "./$3" >rejected 2>&1; then
        echo "Missed $2";exit 1
    fi
    grep -Fq "$4" rejected || { head -5 rejected;exit 1; }
    mv saved "$1"
}
cp unguarded pcb/controller.kicad_sch
reject frozen/default.net 's/(name "j4-p1")/(name "wired")/' guard 'not a singleton'
reject frozen/default.net 's/(ref "J4") (pin "16")/(ref "J4") (pin "1")/' guard 'J4 pin identity'
reject frozen/default.net '/(node (ref "J4") (pin "1")/s/)))$/)) (node (ref "R124") (pin "1")))/' guard 'not a singleton'
reject pcb/controller.kicad_sch 's/660[.]40 541[.]02 180/660.41 541.02 180/' guard 'wrong NC label'
cp before/default.net before/resolved-components.json frozen/
cp original.json bom/controller-parts.json
reject header.tsv 's/C161690/C161691/' model 'part identity'
reject header.tsv 's/BM02B/SM02B/' model 'part identity'
reject elec/src/controller.ato 's/j_feedback[.]p1 ~ bias_good/j_feedback.p2 ~ bias_good/;s/j_feedback[.]p2 ~ selv_gnd/j_feedback.p1 ~ selv_gnd/' model 'pair assignments'
reject elec/src/controller.ato 's/# No connection to j4[.]p1. Keep its isolated plated pad./j4.p1 ~ bias_good/' model 'J4.1 used'
./model
./guard
shasum -a256 --quiet -c "$here/outputs.sha256"
echo 'U522 verified synthetic J16 regeneration, electrical parity, the BOM binding and eight controls. No compilation.'
