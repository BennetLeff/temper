#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$root"
make hardware-baseline-check
sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
identity(){
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    shasum -a 256 --quiet -c "$here/inputs.sha256"
}
identity
rustc --edition 2021 -Dwarnings --test "$here/matching.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -Dwarnings "$here/matching.rs" -o "$tmp/matching"
"$tmp/matching" > "$tmp/results.txt"
diff -u "$here/results.txt" "$tmp/results.txt"
identity
echo 'MATCHING_U200_U202_OK conditional geometric checks only, hold remains'
