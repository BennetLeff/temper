#!/bin/sh
# Executed only after U104 has rebuilt and checked its own inputs and outputs.
set -eu
test -f .scratch && test -f routes/.scratch || exit 1
here=${followup:?}
parent="$here/../terminals"
root=${1:?Temper root}
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
dev=${KICAD_DEV_CLI:?}
work=$PWD
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -14 read.log >&2; exit 1; }
}
for variant in candidate short edge extended;do
    mkdir "$variant"
    (
        cd "$variant"
        cp -R "$src/board/." .
        if test "$variant" = extended;then cp ../candidate/controller.kicad_pcb .
        else cp ../routes/controller.kicad_pcb .;fi
        touch .scratch
        export KICAD_CONFIG_HOME="$work/preparation"
        run "$here/apply.py" "$variant"
        cmp controller.kicad_sch ../routes/controller.kicad_sch
        cmp controller.kicad_dru ../routes/controller.kicad_dru
        shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
        if test "$variant" = candidate || test "$variant" = extended;then
            run ../adapters/measure.py final
            cmp lands.tsv "$parent/../margins/lands.tsv"
            cmp positions.tsv "$parent/../margins/positions.tsv"
            kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu -o artwork/ controller.kicad_pcb >export.log 2>&1 || { tail export.log;exit 1; }
            kicad-cli pcb export drill --drill-origin absolute --excellon-units mm -o artwork/ controller.kicad_pcb >drill.log 2>&1 || { tail drill.log;exit 1; }
            run ../layout/jlc_dfm_check.py "$PWD/controller.kicad_pcb" >dfm.json
            if test "$variant" = extended;then
                jq -e '.tracks==5736' dfm.json >/dev/null
                jq 'del(.tracks)' dfm.json >actual
                jq 'del(.tracks)' "$parent/dfm.json" >expected
                cmp actual expected
                cmp projection.tsv ../candidate/projection.tsv
            else cmp dfm.json "$parent/dfm.json";fi
            run ../layout/check_layout.py "$PWD/controller.kicad_pcb" >layout.txt
            cmp layout.txt "$src/evidence/layout.txt"
            echo 'Reproduced 22 layout checks and U104 DFM.'
        else
            run ../adapters/measure.py "$variant"
            if test "$variant" = edge;then
                awk '$2=="D3" && $8==0 && $9==0 && $10>0 {ok=1} END {exit !ok}' projection.tsv
            fi
        fi
        for pass in stable saved refill; do
            if test "$variant" != candidate && test "$variant" != extended && test "$pass" != refill;then continue;fi
            bin="$dev"
            expected=10.99.0
            ignored=0
            set --
            if test "$pass" = stable;then
                bin=kicad-cli
                expected=10.0.4
                ignored=4
                series=10.0
                jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' "$src/board/controller.kicad_pro" >controller.kicad_pro
            else
                series=10.99
                jq '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' "$src/board/controller.kicad_pro" >controller.kicad_pro
                if test "$pass" = refill;then set -- --refill-zones;fi
            fi
            export KICAD_CONFIG_HOME="$work/next-$variant-$pass"
            mkdir -p "$KICAD_CONFIG_HOME/$series"
            for file in kicad_advanced fp-lib-table sym-lib-table;do
                cp "$work/preparation/10.0/$file" "$KICAD_CONFIG_HOME/$series/"
            done
            "$bin" pcb drc --all-track-errors --schematic-parity --severity-all --format json "$@" --output "$pass.json" controller.kicad_pcb > "$pass.log" 2>&1 || { tail "$pass.log";exit 1; }
            echo "$variant $pass"
            grep 'Found ' "$pass.log"
            jq -e --arg ver "$expected" --argjson n "$ignored" '.kicad_version==$ver and .source=="controller.kicad_pcb" and (.included_severities|sort)==["error","exclusion","warning"] and .unconnected_items==[] and .schematic_parity==[] and (.ignored_checks|length)==$n' "$pass.json" >/dev/null
            if test "$variant" = short;then
                jq -e '([.violations[].type]|sort)==["hole_clearance","shorting_items"] and all(.violations[]; (.items|map(.description)|join(" ")|contains("rtd_sense_n_ext") and contains("selv_gnd")))' "$pass.json" >/dev/null
            else
                jq -e '.violations==[]' "$pass.json" >/dev/null
            fi
            shasum -a 256 --quiet -c saved.sha256
        done
    )
done
