#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256")
(cd "$here/../edgewire"; shasum -a256 --quiet -c results.sha256)
cd "$here"
shasum -a256 --quiet -c results.sha256
out=$(mktemp)
trap 'rm -f "$out"' EXIT
sh run.sh >"$out"
cmp results.txt "$out"
cat "$out"
echo 'U480 verified timed feedback, stale evidence refusal and the exact imitation limit. Offline only.'
