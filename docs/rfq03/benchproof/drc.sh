#!/usr/bin/env bash
# Native KiCad DRC on the archived fills. Use a new, isolated output directory.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
test $# = 1
if test "$1" = --saved;then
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
unzip -q "$here/Temper-Bench1-Copper-Study.zip"
cd Temper-Bench1-Copper-Study
identity() {
    shasum -a256 --quiet -c manifest.sha256
    shasum -a256 --quiet -c "$here/copper.sha256"
}
identity
validate() {
    jq -e --slurpfile project section.kicad_pro '
        .source=="section.kicad_pcb" and .kicad_version=="10.0.4"
        and (.included_severities|sort)==["error","exclusion","warning"]
        and (.ignored_checks|map(.key)|sort)==($project[0].board.design_settings.rule_severities|to_entries|map(select(.value=="ignore").key)|sort)
        and $project[0].board.design_settings.drc_exclusions==[]
        and .unconnected_items==[] and .schematic_parity==[] and .violations==[]
    ' "$1" >/dev/null
}
if test "$1" = --saved;then
    (cd "$here";shasum -a256 --quiet -c native.sha256)
    for report in "$here"/native/cli-{1,2,3}.json;do validate "$report";done
    jq -es '(map(.date)|unique|length)==3 and (map(del(.date))|unique|length)==1' "$here"/native/cli-{1,2,3}.json >/dev/null
    echo "Three saved native reports agree. Zero errors, warnings, opens and parity issues. No fresh DRC."
    exit 0
fi
mkdir -p ../settings/10.0
cp "${KICAD_CONFIG_HOME:-$HOME/Library/Preferences/kicad}"/10.0/{fp-lib-table,sym-lib-table} ../settings/10.0/
echo MaximumThreads=3 > ../settings/10.0/kicad_advanced
export KICAD_CONFIG_HOME="$out/settings"
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --severity-all -o "$out/drc.json" section.kicad_pcb
identity
validate "$out/drc.json"
