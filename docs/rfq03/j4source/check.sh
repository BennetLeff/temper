#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$root";make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
}
identity
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
export KICAD_CONFIG_HOME="$w/config" KICAD_CACHE_HOME="$w/cache" KICAD_DOCUMENTS_HOME="$w/docs"
test "$(kicad-cli version)" = 10.0.4
sh "$here/../c53source/prepare.sh" "$root" "$w/unit"
cd "$w/unit"
patch -s -F0 -p1 -i "$here/controller.patch"
shasum -a256 --quiet -c "$here/applied.sha256"
(cd pcb
 patch -s -F0 -p1 -i "$here/../j4split/feedback.patch"
 grep '  controller.kicad_sch$' "$here/../j4split/merged.sha256" | shasum -a256 --quiet -c -
 kicad-cli sch export netlist --format kicadxml -o endpoints.xml controller.kicad_sch >net.log 2>&1)
cp "$here/sourcing.tsv" .
rustc --edition 2021 -Dwarnings "$here/audit.rs" -o audit
./audit
reject(){
    cp "$1" saved
    sed "$2" saved >"$1"
    if cmp -s saved "$1" || ./audit >reject.log 2>&1;then echo "Missed control $2";exit 1;fi
    grep -q 'panicked' reject.log
    mv saved "$1"
}
a=elec/src/controller.ato
reject "$a" 's/# No connection to j4.p1.*/j4.p1 ~ bias_good/'
reject "$a" 's/j4.p4 ~ selv_gnd/j4.p4 ~ v3v3/'
reject "$a" 's/j_feedback.p1 ~ bias_good/j_feedback.p1 ~ selv_gnd/'
reject "$a" 's/r_bias_ser.value = 10kohm/r_bias_ser.value = 1kohm/'
reject elec/src/controller_parts.ato 's/signal IO35 ~ pin 28/signal IO35 ~ pin 29/'
reject pcb/endpoints.xml 's/unconnected-(J4-Pad1)/bias_good_j16/g'
reject sourcing.tsv 's/TPS3823A-/TPS3823-/'
reject sourcing.tsv 's/SSHL-002T-P0.2/MINI-SSHL-002T-P0.2/'
reject sourcing.tsv 's/61289/2/'
reject sourcing.tsv 's/75384/0/'
./audit >/dev/null
identity
echo 'U519 verified the controller source patch and separate supply observations. Ten controls rejected.'
