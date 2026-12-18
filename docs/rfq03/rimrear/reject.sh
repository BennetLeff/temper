#!/bin/sh
# Restore the tempting high-coverage elbow on a fresh, disposable board only.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch
shasum -a256 --quiet -c "$here/boards.sha256"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R balanced/libs balanced/fp-lib-table balanced/controller.kicad_dru balanced/controller.kicad_sch "$work/"
mkdir -p "$work/config/10.99"
for item in kicad_advanced fp-lib-table sym-lib-table;do
    cp "preparation/10.0/$item" "$work/config/10.99/"
done
jq '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' balanced/controller.kicad_pro >"$work/controller.kicad_pro"
test "$(grep -Fc '181.46 28.35)' balanced/controller.kicad_pcb)" = 2
sed 's/181[.]46 28[.]35)/181.65 28.2)/' balanced/controller.kicad_pcb >"$work/controller.kicad_pcb"
cd "$work"
KICAD_CONFIG_HOME="$work/config" "${KICAD_DEV_CLI:?}" pcb drc --all-track-errors --schematic-parity --severity-all --refill-zones --format json --output rejected.json controller.kicad_pcb >drc.log 2>&1 || { tail drc.log;exit 1; }
jq -S 'del(.date) | .violations|=sort_by(.type)' rejected.json >actual
cmp actual "$here/rejected.json"
echo 'Rejected the rear elbow with copper and drill conflicts at (182, 27) mm.'
