#!/bin/sh
# Validate the saved receipt or a new run against the same configuration.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
validate() {
    jq -ecS --arg source "$1.kicad_pcb" '
        select(.source == $source and .kicad_version == "10.0.4" and
          (.date | type == "string" and length > 0) and
          (.included_severities | sort) == ["error","exclusion","warning"] and
          (.ignored_checks | map(.key) | sort) == [
            "footprint_filters_mismatch","footprint_type_mismatch","missing_courtyard",
            "track_not_centered_on_via","tuning_profile_track_geometries"] and
          .violations == [] and .unconnected_items == [] and .schematic_parity == [])
        | del(.date)' "$2"
}
if test "$#" -eq 2; then
    validate "$1" "$2"
    exit
fi
test "$#" -eq 0
cd "$here"
shasum -a256 --quiet -c reports.sha256
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
for name in controller ui tab; do
    validate "$name" "reports/$name-original-1.json" > "$temp/$name"
    for state in original refilled; do
        for n in 1 2 3; do
            validate "$name" "reports/$name-$state-$n.json" > "$temp/candidate"
            cmp "$temp/$name" "$temp/candidate"
        done
    done
done
for mutation in '.violations=[{"severity":"warning"}]' '.unconnected_items=[{}]' \
    '.schematic_parity=[{}]' 'del(.schematic_parity)' '.ignored_checks += [{"key":"clearance"}]' \
    '.included_severities=["error"]' '.source="ui.kicad_pcb"' '.kicad_version="9"'; do
    jq "$mutation" reports/controller-original-1.json > "$temp/broken"
    if validate controller "$temp/broken" >/dev/null; then
        echo "Missed $mutation" >&2
        exit 1
    fi
done
echo '18 pinned reports agree within each board. Eight altered reports rejected.'
