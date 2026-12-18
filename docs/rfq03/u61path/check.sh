#!/bin/sh
# Source the pinned U61 runner with its own $0 to retain the temporary rebuild
# only through the following comparison. Its EXIT trap then cleans everything.
set -eu
export LC_ALL=C
study=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root containing original worktrees}" && pwd)
export study
cd "$study"
shasum -a256 --quiet -c inputs.sha256
(cd "$root"
 make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$study/../originals.sha256"
 shasum -a256 --quiet -c "$study/../margin/inputs.sha256")
sh -c '. "$0"; sh "$study/evaluate.sh"' "$study/../integration/check.sh" "$root"
(cd "$root"; shasum -a256 --quiet -c "$study/../originals.sha256")
shasum -a256 --quiet -c inputs.sha256
echo 'U458 verified the conditional U61 leakage counterexample. Stage15b J4 stays disconnected.'
