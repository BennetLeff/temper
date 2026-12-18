#!/bin/sh
set -eu
: "${KICAD_DEV_CLI:?}"
test "$("$KICAD_DEV_CLI" version)" = 10.99.0
test "$(kicad-cli version)" = 10.0.4
echo "920e960f0e9aa45efc496ac3fe1c4151bbe63b3ef70f971913d6b959a7bd6eeb  $KICAD_DEV_CLI" | shasum -a256 --quiet -c -
for variant in refill saved stable; do
    set --
    bin=$KICAD_DEV_CLI
    ver=10.99.0
    ignores=0
    if test "$variant" = refill; then set -- --refill-zones; fi
    if test "$variant" = stable; then
        bin=kicad-cli
        ver=10.0.4
        ignores=4
        jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' original.pro >controller.kicad_pro
    else
        cp expanded controller.kicad_pro
    fi
    shasum -a256 controller.kicad_pro fp-lib-table >rules
    for i in 1 2 3; do
        out="$variant-$i"
        "$bin" pcb drc --all-track-errors --schematic-parity --severity-all --format json "$@" --output "$out.json" controller.kicad_pcb >"$out.log" 2>&1 || { tail -7 "$out.log";exit 1; }
        shasum -a256 --quiet -c saved.sha256 rules
        jq -e --arg ver "$ver" --argjson ignores "$ignores" '
           .kicad_version==$ver and .source=="controller.kicad_pcb" and
           (.included_severities|sort)==["error","exclusion","warning"] and
           (.ignored_checks|length)==$ignores and
           .violations==[] and .unconnected_items==[] and .schematic_parity==[]
        ' "$out.json" >/dev/null || { tail -10 "$out.log";exit 1; }
        echo "U506 $variant $i passed"
    done
done
