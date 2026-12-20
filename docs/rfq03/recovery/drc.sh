#!/usr/bin/env bash
# Optional desktop check. Preserve the original rule set and capture all findings.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
test $# = 1
test "$(kicad-cli version)" = 10.0.4
mkdir "${1:?new report directory required}"
cd "$1"
out=$PWD
(cd "$here";shasum -a256 --quiet -c archive.sha256)
unzip -q "$here/Temper-PS2-Fit-Study.zip"
cd Temper-PS2-Fit-Study
shasum -a256 --quiet -c manifest.sha256
shasum -a256 --quiet -c "$here/inputs.sha256"
mkdir -p ../settings/10.0
cp "${KICAD_CONFIG_HOME:-$HOME/Library/Preferences/kicad}"/10.0/{fp-lib-table,sym-lib-table} ../settings/10.0/
echo MaximumThreads=3 > ../settings/10.0/kicad_advanced
export KICAD_CONFIG_HOME="$out/settings"
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --severity-all -o "$out/drc.json" section.kicad_pcb
shasum -a256 --quiet -c manifest.sha256
jq -e '.source=="section.kicad_pcb" and .kicad_version=="10.0.4" and .unconnected_items==[] and .schematic_parity==[] and (.violations|all(.severity=="warning"))' "$out/drc.json"
