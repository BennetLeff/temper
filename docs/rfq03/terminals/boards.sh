#!/bin/sh
# Called inside the pinned U100 replay's temporary directory.
set -eu
export LC_ALL=C
test -f .scratch && test -f final/.scratch || exit 1
root=${1:?Temper root}
here=${extension:?}
old="$here/../margins"
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
dev=${KICAD_DEV_CLI:?}
work=$PWD
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -14 read.log >&2;exit 1; }
}
plot(){
    kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu -o artwork/ controller.kicad_pcb >export.log 2>&1 || { tail export.log;exit 1; }
    kicad-cli pcb export drill --drill-origin absolute --excellon-units mm -o artwork/ controller.kicad_pcb >drill.log 2>&1 || { tail drill.log;exit 1; }
}
export KICAD_CONFIG_HOME="$work/preparation"
mkdir reference
cp -R final/. reference/
cp "$src/board/controller.kicad_pro" reference/
(cd reference;plot)
for variant in minimal routes;do
    cp -R final "$variant"
    (
        cd "$variant"
        cp "$src/board/controller.kicad_pro" .
        run "$here/apply.py" "$variant"
        run ../adapters/measure.py final
        tail -8 "$old/projection.tsv" >expected
        cmp projection.tsv expected
        cmp lands.tsv "$old/lands.tsv"
        cmp positions.tsv "$old/positions.tsv"
        cmp controller.kicad_sch ../final/controller.kicad_sch
        cmp controller.kicad_dru ../final/controller.kicad_dru
        shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
        plot
        run ../layout/jlc_dfm_check.py "$PWD/controller.kicad_pcb" >dfm.json
        jq -e '.status=="PASS" and .failures==[] and .vias==1328' dfm.json >/dev/null
        if test "$variant" = routes;then
            cmp dfm.json "$here/dfm.json"
            run ../layout/check_layout.py "$PWD/controller.kicad_pcb" >layout.txt
            cmp layout.txt "$src/evidence/layout.txt"
            echo 'Reproduced 22 layout checks.'
        fi
        for pass in stable saved refill; do
            bin="$dev"
            expected=10.99.0
            ignored=0
            set --
            if test "$pass" = stable; then
                bin=kicad-cli
                expected=10.0.4
                ignored=4
                series=10.0
                jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' "$src/board/controller.kicad_pro" > controller.kicad_pro
            else
                series=10.99
                jq '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' "$src/board/controller.kicad_pro" > controller.kicad_pro
                if test "$pass" = refill; then set -- --refill-zones; fi
            fi
            export KICAD_CONFIG_HOME="$work/next-$variant-$pass"
            mkdir -p "$KICAD_CONFIG_HOME/$series"
            for file in kicad_advanced fp-lib-table sym-lib-table;do
                cp "$work/preparation/10.0/$file" "$KICAD_CONFIG_HOME/$series/"
            done
            "$bin" pcb drc --all-track-errors --schematic-parity --severity-all --format json "$@" --output "$pass.json" controller.kicad_pcb > "$pass.log" 2>&1 || { tail "$pass.log";exit 1; }
            echo "$variant $pass"
            grep 'Found ' "$pass.log"
            jq -e --arg ver "$expected" --argjson n "$ignored" '.kicad_version==$ver and .source=="controller.kicad_pcb" and (.included_severities|sort)==["error","exclusion","warning"] and .violations==[] and .unconnected_items==[] and .schematic_parity==[] and (.ignored_checks|length)==$n' "$pass.json" >/dev/null
            shasum -a 256 --quiet -c saved.sha256
        done
    )
done
