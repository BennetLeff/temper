#!/bin/sh
# Run the mount trial on disposable copies of both quoted projects.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
src="$root/worktrees/ctrl-c51/zapote/ui-board"
coverage="$here/../coverage"
cli=${KICAD_DEV_CLI:?pinned 10.99.0 CLI required}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
identity(){
    (cd "$here";shasum -a 256 --quiet -c results.sha256)
    (cd "$src";shasum -a 256 --quiet -c "$here/inputs.sha256")
    (cd "$here/..";shasum -a 256 --quiet -c "$coverage/results.sha256")
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
mkdir home temp docs cache
export HOME="$tmp/home" TMPDIR="$tmp/temp"
export KICAD_CONFIG_HOME="$tmp/config" KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
for v in 10.0 10.99;do
    dir="$KICAD_CONFIG_HOME/$v"
    mkdir -p "$dir"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$dir/"
    echo MaximumThreads=1 > "$dir/kicad_advanced"
done
test "$(kicad-cli version)" = 10.0.4
test "$("$cli" version)" = 10.99.0
echo '920e960f0e9aa45efc496ac3fe1c4151bbe63b3ef70f971913d6b959a7bd6eeb  '"$cli" | shasum -a 256 --quiet -c -
grep -E '  \./(ui|tab)/' "$here/../native/inputs.sha256" > sources
for j in ui tab;do
    mkdir "$j"
    cp -R "$src/pcb/libs" "$src/pcb/fp-lib-table" "$j/"
    for ext in pcb pro sch dru;do cp "$src/pcb/$j.kicad_$ext" "$j/";done
done
shasum -a 256 --quiet -c sources
printf 'board\tref\tx_mm\ty_mm\tdrill_or_slot_mm\tradius_mm\tpolygon_inradius_mm\tedge_margin_mm\tpad_box\tpad_margin_mm\tknob_margin_mm\tfeature\n' > holes.tsv
printf 'board\tcomparison\tfile\tsha256_without_time\n' > plots.tsv
printf 'board\tkicad\tstate\tpass\tviolations\topens\tparity\tignored\n' > drc.tsv
checked(){
    "$@" > command.log 2>&1 || { tail -5 command.log >&2;exit 1; }
    if grep -Ei 'assert .*failed|fatal error' command.log >&2;then exit 1;fi
}
drc(){
    bin=$1
    version=$2
    state=$3
    pass=$4
    shift 4
    report="$state-$version-$pass.json"
    test ! -e "$report"
    checked "$bin" pcb drc --all-track-errors --severity-all --schematic-parity --format json "$@" --output "$report" "$j.kicad_pcb"
    grep -q 'Found 0 schematic parity issues' command.log
    jq -er --arg job "$j" --arg version "$version" --arg state "$state" --arg pass "$pass" '
      select(.source==($job+".kicad_pcb") and .kicad_version==$version and
        (.included_severities|sort)==["error","exclusion","warning"] and
        .ignored_checks==[] and .unconnected_items==[] and .schematic_parity==[] and
        (.violations|type)=="array" and
        (if $state=="oversize" then
          (all(.violations[]; .type=="courtyards_overlap") and
           ([.violations[].items|map(.description|sub("^Footprint ";""))|sort]|sort)==
           (if $job=="ui" then [["BZ1","H1"],["C18","H3"],["H3","J7"],["H3","U5"]]
            else [["H1","J9"],["H1","U7"],["H2","J9"],["H2","R28"]] end))
         else .violations==[] end)) |
      [$job,$version,$state,$pass,(.violations|length),(.unconnected_items|length),
      (.schematic_parity|length),(.ignored_checks|length)]|@tsv' "$report" >> "$tmp/drc.tsv" ||
        { jq -c '.violations[:3]' "$report" >&2;exit 1; }
}
for j in ui tab;do
    (
        cd "$j"
        mkdir test direct
        checked env LC_ALL=en_US.UTF-8 "$kpy" -IB "$coverage/centers.py" "$coverage/expanded.json" "$j"
        jq -e --arg j "$j" 'if $j=="ui" then .[1] else .[2] end' "$coverage/centers.json" > expected.json
        jq -e --slurpfile expected expected.json '. == $expected[0]' trial.json >/dev/null
        cp "$j.kicad_pcb" direct/
        for dir in direct test;do
            cp -R libs fp-lib-table "$j.kicad_sch" "$j.kicad_dru" "$dir/"
            cp "$j.kicad_pro" "$dir/"
        done
        cp -R test trial
        for dir in direct trial;do
            (cd "$dir";python3 -IB "$here/add.py" "$j")
        done
        for dir in . direct test trial;do
            (
                cd "$dir"
                checked kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts -o art/ "$j.kicad_pcb"
                checked kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o art/ "$j.kicad_pcb"
            )
        done
        (
            cd trial
            jq -e '.board.design_settings.rule_severities |=
              (select([to_entries[]|select(.value=="ignore").key]|sort==[
              "footprint_filters_mismatch","footprint_type_mismatch","missing_courtyard",
              "track_not_centered_on_via","tuning_profile_track_geometries"])
              |map_values(if .=="ignore" then "warning" else . end))' "../$j.kicad_pro" > "$j.kicad_pro"
            shasum -a 256 "$j.kicad_pcb" "$j.kicad_pro" "$j.kicad_sch" "$j.kicad_dru" fp-lib-table libs/*/*.kicad_mod > audit
            LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/measure.py" "$j" >> "$tmp/holes.tsv" 2> inspect.log || { tail inspect.log;exit 1; }
            if grep -Ei 'assert .*failed|fatal error' inspect.log;then exit 1;fi
            for pass in 1 2 3;do
                drc kicad-cli 10.0.4 saved "$pass"
                drc "$cli" 10.99.0 saved "$pass"
                drc "$cli" 10.99.0 refilled "$pass" --refill-zones
            done
            shasum -a 256 --quiet -c audit
        )
        python3 -IB "$here/artwork.py" "$j" "$tmp/holes.tsv" >> "$tmp/plots.tsv"
        sh "$here/negative.sh" "$j" "$kpy"
        cp -R trial bad
        (
            cd bad
            if test "$j" = ui;then dia=7;from='4[.]5';to=10;else dia=2.7;from=3;to=7;fi
            for file in "$j.kicad_pcb" "libs/Temper_UI_holes.pretty/NPTH_${dia}mm.kicad_mod";do
                sed "s/(end $from 0) (stroke/(end $to 0) (stroke/g" "$file" > altered
                mv altered "$file"
            done
            drc "$cli" 10.99.0 oversize 1
        )
        echo "$j verified with saved and refilled copper and a failing overlap control."
    )
done
shasum -a 256 --quiet -c sources
identity
for name in holes plots drc;do cmp "$name.tsv" "$here/$name.tsv";done
echo 'Ten two-sided mounting courtyards verified on disposable copies. Original boards unchanged.'
