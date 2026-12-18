#!/bin/sh
set -eu
export KICAD_CONFIG_HOME="$PWD/config"
for pass in saved refill stable; do
    bin=${KICAD_DEV_CLI:?}
    expected=10.99.0
    ignored=0
    set --
    if test "$pass" = stable;then
        bin=kicad-cli
        expected=10.0.4
        ignored=4
        jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' original.pro >controller.kicad_pro
    else
        jq '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' original.pro >controller.kicad_pro
        if test "$pass" = refill;then set -- --refill-zones;fi
    fi
    for attempt in 1 2 3;do
        "$bin" pcb drc --all-track-errors --schematic-parity --severity-all --format json "$@" --output "$pass.json" controller.kicad_pcb > "$pass.log" 2>&1 || { tail "$pass.log";exit 1; }
        jq -e --arg ver "$expected" --argjson n "$ignored" '.kicad_version==$ver and .source=="controller.kicad_pcb" and (.included_severities|sort)==["error","exclusion","warning"] and .violations==[] and .unconnected_items==[] and .schematic_parity==[] and (.ignored_checks|length)==$n' "$pass.json" >/dev/null || { head -40 "$pass.json";exit 1; }
        echo "U428 $pass $attempt passed"
    done
done
cp original.pro controller.kicad_pro
