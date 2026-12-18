#!/bin/sh
# Rebuild two rejected controls and the U97–U100 alternative from a pinned R8 copy.
set -eu
export LC_ALL=C
current=$(cd "$(dirname "$0")" && pwd)
study="$current/../underside"
export previous="$study" current
here="$study/../placement"
cov="$here/../coverage"
root=$(cd "${1:?original Temper root}" && pwd)
ctrl="$root/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
dev=${KICAD_DEV_CLI:?pinned 10.99.0 executable}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
test "$(kicad-cli version)" = 10.0.4
echo "920e960f0e9aa45efc496ac3fe1c4151bbe63b3ef70f971913d6b959a7bd6eeb  $dev" | shasum -a 256 --quiet -c -
identity(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$ctrl"; shasum -a 256 --quiet -c "$here/rules.sha256")
    (cd "$src"
      echo 'aa2dca625e0f64356c0547f82ac79a20cc691d39a8cf46df1f6d6ad909420456  SHA256SUMS' | shasum -a 256 --quiet -c -
      shasum -a 256 --quiet -c SHA256SUMS)
    (cd "$here/..";shasum -a 256 --quiet -c coverage/results.sha256)
    (cd "$current";shasum -a 256 --quiet -c results.sha256)
    (cd "$study";shasum -a 256 --quiet -c results.sha256)
    (cd "$here";shasum -a 256 --quiet -c results.sha256)
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
rustc --edition 2021 -Dwarnings --test "$current/budget.rs" -o tests
./tests
rustc --edition 2021 -Dwarnings "$current/budget.rs" -o budget
./budget "$current" > budget.tsv
cmp budget.tsv "$current/budget.tsv"
mkdir adapters
cp "$study/measure.py" "$study/verify.rs" "$study/drills.py" "$study/cad.sh" adapters/
patch -s -p1 -F0 -i "$current/replay.patch"
rustc --edition 2021 -Dwarnings adapters/verify.rs -o verify
rustc --edition 2021 -Dwarnings "$study/drills.rs" -o drill-check
mkdir -p cache docs home temp tools layout
while read -r _ file; do
    case "$file" in
        layout/*.py|tools/*.py) cp "$ctrl/$file" "$file";;
    esac
done < "$here/rules.sha256"
patch -s -p1 -F0 -i "$here/back.patch"
config(){
    export KICAD_CONFIG_HOME="$tmp/$1"
    mkdir -p "$KICAD_CONFIG_HOME/$2"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$KICAD_CONFIG_HOME/$2/"
    echo MaximumThreads=1 > "$KICAD_CONFIG_HOME/$2/kicad_advanced"
}
(
    export HOME="$tmp/home" TMPDIR="$tmp/temp" KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
    config preparation 10.0
    cp -R "$src/board" pcb
    cd pcb
    mkdir test
    touch .scratch
    run(){
        LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2> read.log || { tail -14 read.log >&2; exit 1; }
    }
    run "$cov/centers.py" "$cov/expanded.json" controller > center.log
    echo 'a9bd186c3d968a7fc66026a63d723f3e41ffb177068f3013e6bfa4323c826aee  test/controller.kicad_pcb' | shasum -a 256 --quiet -c -
    cp test/controller.kicad_pcb .
    run "$here/reverse.py"
    cmp reverse.tsv "$here/reverse.tsv"
    run "$here/plane.py"
    cmp plane.tsv "$here/plane.tsv"
    cd ..
    mv pcb original
    cp -R original base
    (cd base
     run "$study/change.py" final
     run "$study/measure.py" final
     cmp lands.tsv "$study/lands.tsv"
     tail -8 "$study/projection.tsv" > expected
     cmp projection.tsv expected)
    for variant in conflict back_only final; do
        cp -R base "$variant"
        edit="$variant"
        if test "$edit" = final; then edit=candidate; fi
        (cd "$variant"
         run "$current/shift.py" "$edit"
         if test "$variant" != conflict; then run ../adapters/measure.py final; fi)
        echo "Rebuilt $variant"
    done
    jq -e '.board.design_settings.rules.max_error==0.005' final/controller.kicad_pro >/dev/null
    run "$current/inner.py" base back_only final > inner.tsv
    cmp inner.tsv "$current/inner.tsv"
    head -1 "$study/projection.tsv" > candidate.tsv
    cat final/projection.tsv >> candidate.tsv
    cmp candidate.tsv "$current/projection.tsv"
    # Reuse the preceding five sensitivity controls with this candidate in slot six.
    head -41 "$study/projection.tsv" > projection.tsv
    cat final/projection.tsv >> projection.tsv
    cp final/lands.tsv .
    ./verify . > solder.tsv
    cmp solder.tsv "$current/solder.tsv"
    kicad-cli pcb export drill --drill-origin absolute --excellon-units mm -o ./ final/controller.kicad_pcb > drill.log 2>&1 || { tail drill.log;exit 1; }
    run adapters/drills.py "$src/board/controller.kicad_pcb" original/controller.kicad_pcb final/controller.kicad_pcb
    ./drill-check > drills.tsv
    cmp drills.tsv "$current/drills.tsv"
    cd final
    cmp lands.tsv "$current/lands.tsv"
    cmp positions.tsv "$current/positions.tsv"
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru > before
    run ../layout/jlc_dfm_check.py "$PWD/controller.kicad_pcb" > dfm.json
    cmp dfm.json "$current/dfm.json"
    run ../layout/check_layout.py "$PWD/controller.kicad_pcb" > layout.txt
    cmp layout.txt "$src/evidence/layout.txt"
    echo 'Eight B.Cu placements, eight direct returns and 22 adapted layout checks reproduced.'
    for mode in stable saved refill; do
        bin="$dev"
        expected=10.99.0
        ignored=0
        set --
        if test "$mode" = stable; then
            config stable 10.0
            bin=kicad-cli
            expected=10.0.4
            ignored=4
            jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' "$src/board/controller.kicad_pro" > controller.kicad_pro
        else
            config "$mode" 10.99
            jq '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' "$src/board/controller.kicad_pro" > controller.kicad_pro
            if test "$mode" = refill;then set -- --refill-zones;fi
        fi
        "$bin" pcb drc --all-track-errors --schematic-parity --severity-all --format json "$@" --output "$mode.json" controller.kicad_pcb > "$mode.log" 2>&1 || { tail "$mode.log";exit 1; }
        echo "$mode"
        grep 'Found ' "$mode.log"
        jq -e --arg ver "$expected" --argjson n "$ignored" '.kicad_version==$ver and .source=="controller.kicad_pcb" and (.included_severities|sort)==["error","exclusion","warning"] and .violations==[] and .unconnected_items==[] and .schematic_parity==[] and (.ignored_checks|length)==$n' "$mode.json" >/dev/null
        shasum -a 256 --quiet -c before
    done
    for variant in conflict back_only; do
        (cd "../$variant"
         cp ../final/controller.kicad_pro .
         "$dev" pcb drc --all-track-errors --schematic-parity --severity-all --format json --refill-zones --output control.json controller.kicad_pcb > control.log 2>&1 || { tail control.log; exit 1; }
         jq -e '.kicad_version=="10.99.0" and .unconnected_items==[] and .schematic_parity==[] and .ignored_checks==[]' control.json >/dev/null
         if test "$variant" = conflict; then
             jq -e '([.violations[].type]|sort)==["clearance","clearance","hole_clearance"]' control.json >/dev/null
         else
             jq -e '.violations==[]' control.json >/dev/null
         fi
         echo "$variant matched the expected expanded DRC result")
    done
)
if test "${2:-}" = --full; then
    sh adapters/cad.sh "$root"
    sh "$current/witness.sh" "$root"
fi
identity
echo 'HOLD. Trial geometry only. Verify tolerances, analog routing, shifted mounts and assembly.'
