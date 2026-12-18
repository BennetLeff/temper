#!/bin/sh
# Run from a disposable working directory created by check.sh.
set -eu
test -f .scratch
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/ui-board/pcb"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
cli=${KICAD_DEV_CLI:?pinned 10.99.0 CLI required}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
echo '920e960f0e9aa45efc496ac3fe1c4151bbe63b3ef70f971913d6b959a7bd6eeb  '"$cli" | shasum -a256 --quiet -c -
mkdir home temp docs cache tab
export KICAD_CONFIG_HOME="$PWD/config" KICAD_DOCUMENTS_HOME="$PWD/docs" KICAD_CACHE_HOME="$PWD/cache"
export HOME="$PWD/home" TMPDIR="$PWD/temp"
for v in 10.0 10.99;do
    dir="$KICAD_CONFIG_HOME/$v"
    mkdir -p "$dir"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$dir/"
    echo MaximumThreads=1 > "$dir/kicad_advanced"
done
test "$(kicad-cli version)" = 10.0.4 && test "$("$cli" version)" = 10.99.0 || exit 1
checked(){
    "$@" >command.log 2>&1 || { tail -6 command.log >&2;exit 1; }
    if grep -Ei 'assert .*failed|fatal error' command.log >&2;then exit 1;fi
}
cp -R "$src/libs" "$src/fp-lib-table" tab/
for ext in pcb pro sch dru;do cp "$src/tab.kicad_$ext" tab/;done
grep '  \./tab/' "$here/../native/inputs.sha256" |shasum -a256 --quiet -c -
cd tab
mkdir test
checked env LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/../coverage/centers.py" "$here/../coverage/expanded.json" tab
jq -e '.[2]' "$here/../coverage/centers.json" > expected.json
jq -e --slurpfile expected expected.json '. == $expected[0]' trial.json >/dev/null
cp -R libs fp-lib-table tab.kicad_sch tab.kicad_dru test/
jq -e '.board.design_settings.rule_severities |=
    (select([to_entries[]|select(.value=="ignore").key]|sort==[
    "footprint_filters_mismatch","footprint_type_mismatch","missing_courtyard",
    "track_not_centered_on_via","tuning_profile_track_geometries"])
    |map_values(if .=="ignore" then "warning" else . end))' tab.kicad_pro >test/tab.kicad_pro
cp -R test trial
cd trial
python3 -IB "$here/../mounts/add.py" tab
python3 -IB "$here/enlarge.py"
shasum -a256 tab.kicad_pcb tab.kicad_sch tab.kicad_dru tab.kicad_pro libs/Temper_UI_holes.pretty/NPTH_3.3mm.kicad_mod > board.sha256
for f in . ../test; do
    (cd "$f"
    checked kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts -o art/ tab.kicad_pcb
    checked kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o art/ tab.kicad_pcb)
done
drc(){
    bin=$1
    version=$2
    report=$3
    shift 3
    checked "$bin" pcb drc --all-track-errors --severity-all --schematic-parity --format json "$@" --output "$report" tab.kicad_pcb
    grep -q 'Found 0 schematic parity issues' command.log
    jq -e --arg version "$version" '
        .source=="tab.kicad_pcb" and .kicad_version==$version and
        (.included_severities|sort)==["error","exclusion","warning"] and
        .ignored_checks==[] and .unconnected_items==[] and .schematic_parity==[] and .violations==[]' "$report" >/dev/null ||
        { jq -c '.violations[:3]' "$report" >&2;exit 1; }
}
for pass in 1 2 3;do
    drc kicad-cli 10.0.4 "stable-$pass.json"
    drc "$cli" 10.99.0 "dev-$pass.json"
    drc "$cli" 10.99.0 "refill-$pass.json" --refill-zones
done
shasum -a256 --quiet -c board.sha256
echo 'Nine tab checks passed without ignores, violations, opens or schematic differences.'
cmp "$here/board.sha256" board.sha256
python3 -IB "$here/plots.py"
