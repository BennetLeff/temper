#!/usr/bin/env bash
# Run KiCad by default. --saved only verifies the captured GUI evidence.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
test $# = 1
if test "$1" = --saved; then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    cd "$tmp"
else
    test "$(kicad-cli version)" = 10.0.4
    mkdir "${1:?new report directory required}"
    cd "$1"
fi
out=$PWD
(cd "$here";shasum -a256 --quiet -c archive.sha256)
unzip -q "$here/Temper-Unified-Study.zip"
cd Temper-Unified-Study
shasum -a256 --quiet -c manifest.sha256
shasum -a256 --quiet -c "$here/copper.sha256"
if test "$1" = --saved; then
    cd "$here"
    shasum -a256 --quiet -c desktop.sha256
    grep -Fxq '** Report includes: Errors, Warnings **' final.rpt
    grep -Fxq '** Found 0 unconnected pads **' final.rpt
    grep -Fxq '** Found 0 Footprint errors **' final.rpt
    total=$(grep -c '^\[' final.rpt)
    grep -Fxq "** Found $total DRC violations **" final.rpt
    test "$(grep -c '; warning$' final.rpt)" = "$total"
    if grep -q '; error$' final.rpt; then exit 1; fi
    echo "Saved desktop report only. 0 errors, $total warnings, 0 opens and 0 parity findings. No fresh DRC."
    exit 0
fi
mkdir -p ../settings/10.0
cp "${KICAD_CONFIG_HOME:-$HOME/Library/Preferences/kicad}"/10.0/{fp-lib-table,sym-lib-table} ../settings/10.0/
echo MaximumThreads=3 > ../settings/10.0/kicad_advanced
export KICAD_CONFIG_HOME="$out/settings"
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --severity-all -o "$out/drc.json" section.kicad_pcb
shasum -a256 --quiet -c manifest.sha256
jq -e '.source=="section.kicad_pcb" and .kicad_version=="10.0.4" and .unconnected_items==[] and .schematic_parity==[] and (.violations|all(.severity=="warning"))' "$out/drc.json"
