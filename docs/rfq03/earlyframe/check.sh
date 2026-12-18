#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    (cd "$here/../framespan"; shasum -a256 --quiet -c results.sha256)
    (cd "$here/../phaseorder"; shasum -a256 --quiet -c results.sha256)
    (cd "$root"; make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
}
identity
record=$(mktemp)
trap 'rm -f "$record"' EXIT
sh "$here/run.sh" "$root" >"$record"
cmp "$here/results.txt" "$record"
cat "$record"
identity
echo 'U624 verified 499392 starts per delay profile and 770 simulated trips. Held HIGH and release exposure remain open.'
