#!/bin/sh
# Run only against private copies of the three RFQ projects.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root}" && pwd)
ctrl="$root/worktrees/ctrl-c51/zapote"
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
cli=${KICAD_DEV_CLI:?absolute path to the headless KiCad 10.99.0 CLI}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
mkdir docs cache home temp config
export KICAD_CONFIG_HOME="$tmp/config"
test "$("$cli" version)" = 10.99.0
test "$(kicad-cli version)" = 10.0.4
echo '920e960f0e9aa45efc496ac3fe1c4151bbe63b3ef70f971913d6b959a7bd6eeb  '"$cli" | shasum -a256 --quiet -c -
export KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
export HOME="$tmp/home" TMPDIR="$tmp/temp"
grep -E '  \./(controller|ui|tab)/' "$here/../native/inputs.sha256" > sources
for job in controller ui tab; do
    src="$ctrl/ui-board/pcb"
    if test "$job" = controller; then src="$ctrl/controller/evidence/c53-order/standard-vias/board"; fi
    mkdir "$job"
    cp -R "$src/libs" "$src/fp-lib-table" "$job/"
    for ext in pcb pro sch dru; do cp "$src/$job.kicad_$ext" "$job/"; done
done
shasum -a256 --quiet -c sources
for job in controller ui tab; do
    (
        cd "$job"
        pro="$job.kicad_pro"
        mv "$pro" original
        jq -e '.board.design_settings.rule_severities |=
            (select([to_entries[] | select(.value=="ignore").key] | sort == [
                "footprint_filters_mismatch","footprint_type_mismatch","missing_courtyard",
                "track_not_centered_on_via","tuning_profile_track_geometries"])
             | map_values(if .=="ignore" then "warning" else . end))' original > "$pro"
        shasum -a256 "$job".kicad_* fp-lib-table > audit
        mkdir test
        LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/centers.py" "$here/expanded.json" "$job" > trial.log 2>&1 || { tail trial.log; exit 1; }
        grep 'changed' trial.log
        if grep -q 'assert .*failed' trial.log; then tail trial.log; exit 1; fi
        for state in saved refilled centered control; do
            if test "$state" = centered; then
                mv "$job.kicad_pcb" saved.pcb
                cp "test/$job.kicad_pcb" .
                shasum -a256 "$job".kicad_* fp-lib-table > audit
            fi
            if test "$state" = control; then
                mv saved.pcb "$job.kicad_pcb"
                cp original "$pro"
                shasum -a256 "$job".kicad_* fp-lib-table > audit
            fi
            export KICAD_CONFIG_HOME="$tmp/$job-$state-config"
            mkdir -p "$KICAD_CONFIG_HOME/10.99"
            cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$KICAD_CONFIG_HOME/10.99/"
            echo MaximumThreads=1 > "$KICAD_CONFIG_HOME/10.99/kicad_advanced"
            set --
            if test "$state" = refilled; then set -- --refill-zones; fi
            "$cli" pcb drc --all-track-errors --schematic-parity --severity-all --format json \
                "$@" --output "$state.json" "$job.kicad_pcb" > drc.log 2>&1 || { tail -10 drc.log; exit 1; }
            shasum -a256 --quiet -c audit
            grep -q 'Found 0 schematic parity issues' drc.log
            jq -eS --arg file "$job.kicad_pcb" --arg state "$state" '
                select(.source==$file and .kicad_version=="10.99.0" and
                    (.included_severities|sort)==["error","exclusion","warning"] and
                    .unconnected_items==[] and .schematic_parity==[] and
                    (if $state=="control" then .violations==[] and (.ignored_checks|length)==5
                    else .ignored_checks==[] and all(.violations[];
                        .severity=="warning" and (.type=="track_not_centered_on_via" or .type=="missing_courtyard"))
                    end)) | del(.date) | .violations |= sort_by([.type, .items[0].uuid])' "$state.json" > "$state.canonical"
        done
        cmp saved.canonical refilled.canonical
        jq -S '.violations |= map(select(.type=="missing_courtyard"))' saved.canonical > holes
        cmp holes centered.canonical || { jq '.violations | map(select(.type!="missing_courtyard"))' centered.json; exit 1; }
        echo "$job saved and refilled agree. Default control is clear."
        # Independent 10.0.4 confirmation with the via check on. The 10.99.0
        # run above keeps all five checks on, including the mounting holes.
        cp -R libs fp-lib-table "$job.kicad_sch" "$job.kicad_dru" test/
        jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' original > "test/$pro"
        (
            cd test
            export KICAD_CONFIG_HOME="$tmp/$job-confirm"
            mkdir -p "$KICAD_CONFIG_HOME/10.0"
            cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$KICAD_CONFIG_HOME/10.0/"
            echo MaximumThreads=1 > "$KICAD_CONFIG_HOME/10.0/kicad_advanced"
            kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --format json \
                --output confirm.json "$job.kicad_pcb" > confirm.log 2>&1 || { tail confirm.log; exit 1; }
            jq -e --arg file "$job.kicad_pcb" '.source==$file and .kicad_version=="10.0.4"
                and .violations==[] and .unconnected_items==[] and .schematic_parity==[]
                and (.ignored_checks|map(.key)|sort)==["footprint_filters_mismatch","footprint_type_mismatch",
                    "missing_courtyard","tuning_profile_track_geometries"]' confirm.json > /dev/null
            echo "$job via check and parity clear on 10.0.4"
        )
        mv original "$pro"
    )
done
shasum -a256 --quiet -c sources
jq -sS . controller/saved.canonical ui/saved.canonical tab/saved.canonical > expanded.json
cmp expanded.json "$here/expanded.json"
jq -sS . controller/trial.json ui/trial.json tab/trial.json > centers.json
cmp centers.json "$here/centers.json"
echo 'Trial cleared all 20 track findings. Ten mounting holes still lack courtyards.'
