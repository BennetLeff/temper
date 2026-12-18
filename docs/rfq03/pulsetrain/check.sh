#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$root"; make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    for group in edgeframe j16bias runproof framespan phaseorder earlyframe j16limit pulseguard;do
        (cd "$here/../$group";shasum -a256 --quiet -c results.sha256)
    done
}
identity
seen=$(mktemp)
trap 'rm -f "$seen"' EXIT
sh "$here/run.sh" >"$seen"
cmp "$here/results.txt" "$seen"
cat "$seen"
identity
echo 'U628 checked 30 traces and three pulse spacings over 921600 corners each. Independent shutdown remains unresolved.'
