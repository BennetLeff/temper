#!/bin/sh
# Run in the U100 replay's scratch directory. Only these copies are ever saved.
set -eu
test -f .scratch && test -f final/.scratch || exit 1
here=${corridor:?}
clock="$here/../clock"
src="${1:?Temper root}/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
work=$PWD
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -14 read.log >&2;exit 1; }
}
{
    echo 'import pcbnew as k'
    sed -n '/^def xy(/,/^old = /{ /^old = /!p; }' "$clock/apply.py"
} >adapters/items.py
# Reuse the pinned edit programs without replaying unrelated historic alternatives.
for variant in routes candidate extended fixed revised;do
    case "$variant" in
        routes) parent=final; edit="$here/../terminals/apply.py";;
        candidate) parent=routes; edit="$clock/apply.py";;
        extended) parent=candidate; edit="$clock/apply.py";;
        *) parent=extended; edit="$here/apply.py";;
    esac
    mkdir "$variant"
    (
        cd "$variant"
        touch .scratch
        cp -R "$src/board/." .
        cp "../$parent/controller.kicad_pcb" .
        export KICAD_CONFIG_HOME="$work/preparation"
        run "$edit" "$variant"
        echo "Built $variant"
        for file in controller.kicad_sch controller.kicad_dru controller.kicad_pro;do
            cmp "$file" "$src/board/$file"
        done
        case "$variant" in routes|candidate) exit 0;; esac
        shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
        run ../adapters/measure.py final
        cmp lands.tsv "$here/../margins/lands.tsv"
        cmp positions.tsv "$here/../margins/positions.tsv"
        awk 'BEGIN{OFS="\t"} $1=="extended" {$1="final";print}' "$clock/returns.tsv" | cmp - projection.tsv
        kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu -o artwork/ controller.kicad_pcb >export.log 2>&1 || { tail export.log;exit 1; }
        kicad-cli pcb export drill --drill-origin absolute --excellon-units mm -o artwork/ controller.kicad_pcb >drill.log 2>&1 || { tail drill.log;exit 1; }
        if test "$variant" = extended;then exit 0;fi
        # Run the all-rules builds first. The stable Mac build can crash reporting markers.
        for pass in refill saved stable;do
            if test "$variant" = fixed && test "$pass" != refill;then continue;fi
            bin=${KICAD_DEV_CLI:?}
            expected=10.99.0
            ignored=0
            series=10.99
            set --
            if test "$pass" = stable;then
                bin=kicad-cli
                expected=10.0.4
                ignored=4
                series=10.0
                jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' "$src/board/controller.kicad_pro" >controller.kicad_pro
            else
                jq '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' "$src/board/controller.kicad_pro" >controller.kicad_pro
                if test "$pass" = refill;then set -- --refill-zones;fi
            fi
            export KICAD_CONFIG_HOME="$work/config-$variant-$pass"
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
        if test "$variant" = fixed;then exit 0;fi
        cp "$src/board/controller.kicad_pro" .
        export KICAD_CONFIG_HOME="$work/preparation"
        run ../layout/jlc_dfm_check.py "$PWD/controller.kicad_pcb" >dfm.json
        jq -e '.tracks==5692' dfm.json >/dev/null
        jq 'del(.tracks)' dfm.json >actual
        jq 'del(.tracks)' "$here/../terminals/dfm.json" >expected
        cmp actual expected
        run ../layout/check_layout.py "$PWD/controller.kicad_pcb" >layout.txt
        cmp layout.txt "$src/evidence/layout.txt"
        shasum -a 256 --quiet -c saved.sha256
        echo 'Reproduced 22 layout checks and DFM.'
    )
done
