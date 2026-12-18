#!/bin/sh
# Keep all KiCad writes in the trial. Do not touch a quote, a worktree PCB or a live CAD document.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "$here/.." && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
case "${2:-}" in ""|--full) ;; *) exit 2 ;; esac
cov="$trial/coverage"
ctrl="$root/worktrees/ctrl-c51/zapote"
src="$ctrl/controller/evidence/c53-order/standard-vias"
bodies="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/body-rfq03/bodies.tsv"
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
dev=${KICAD_DEV_CLI:-}
test "$(kicad-cli version)" = 10.0.4
identity(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$src"
      echo 'aa2dca625e0f64356c0547f82ac79a20cc691d39a8cf46df1f6d6ad909420456  SHA256SUMS' | shasum -a 256 --quiet -c -
      shasum -a 256 --quiet -c SHA256SUMS)
    echo "f7590c87f962ff6edfe9cd13b73d73a5a25d0c209c023a196a8b5f783dc49d03  $bodies" | shasum -a 256 --quiet -c -
    (cd "$trial";shasum -a 256 --quiet -c coverage/results.sha256)
    (cd "$trial/trunk";shasum -a 256 --quiet -c results.sha256)
    (cd "$here";shasum -a 256 --quiet -c results.sha256)
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
rustc --edition 2021 -Dwarnings -O --test "$here/verify.rs" -o tests
./tests
rustc --edition 2021 -Dwarnings -O "$here/verify.rs" -o verify
./verify "$bodies" > neighborhood.tsv
cmp neighborhood.tsv "$here/neighborhood.tsv"
printf 'case\tKiCad\tviolations\topens\tparity\tignored\n' > drc.tsv
mkdir docs cache home temp
original_home="$HOME"
export HOME="$tmp/home" TMPDIR="$tmp/temp" KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
config(){
    export KICAD_CONFIG_HOME="$tmp/$1"
    mkdir -p "$KICAD_CONFIG_HOME/$2"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$KICAD_CONFIG_HOME/$2/"
    echo MaximumThreads=1 > "$KICAD_CONFIG_HOME/$2/kicad_advanced"
}
config preparation 10.0
cp -R "$src/board" base
(
    cd base
    mkdir test
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$cov/centers.py" "$cov/expanded.json" controller > center.log 2>&1 || { tail center.log; exit 1; }
    jq -S '.[0]' "$cov/centers.json" > expected
    jq -S . trial.json > actual
    cmp expected actual
)
build(){
    mkdir "$1"
    (
        cd "$1"
        cp ../base/test/controller.kicad_pcb .
        cp -R ../base/libs ../base/fp-lib-table ../base/controller.kicad_sch ../base/controller.kicad_pro ../base/controller.kicad_dru .
        mkdir result
        LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/place.py" "$1" >place.log 2>&1 || { tail -15 place.log;exit 1; }
        grep checked place.log
        cp -R libs fp-lib-table controller.kicad_sch controller.kicad_pro controller.kicad_dru result/
        if test "$1" = trial; then
            cmp report.json "$here/drills.json"
            echo 'f4e6b4d6bd7e7c55a0ced2698eaa5160aa7e2313e2857543b785a825037f86f4  result/controller.kicad_pcb' | shasum -a 256 --quiet -c -
        fi
    )
}
build trial
for dir in base trial/result; do
    (cd "$dir"; kicad-cli pcb export pos --side both --format csv --units mm -o pos.csv controller.kicad_pcb)
done
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/positions.py" "$src/REVIEW-cpl.csv" base/pos.csv trial/result/pos.csv
cmp positions.tsv "$here/positions.tsv"
for dir in base trial/result; do
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/entry.py" "$dir/controller.kicad_pcb" > "$dir/entry.tsv" 2> "$dir/entry.log" || { tail "$dir/entry.log";exit 1; }
done
(
    HOME="$original_home" rustc --edition 2021 -Dwarnings --test "$here/entry.rs" -o edge_tests
    ./edge_tests
    HOME="$original_home" rustc --edition 2021 -Dwarnings "$here/entry.rs" -o entry
    ./entry base/entry.tsv trial/result/entry.tsv "$bodies" > edges.tsv
    cmp edges.tsv "$here/edges.tsv"
    echo 'Eight direct ground returns. Seven gaps exceed 3 mm on both boards.'
)
run_drc(){
    bin=$1
    name=$2
    shift 2
    shasum -a 256 controller.kicad_pcb controller.kicad_pro controller.kicad_dru controller.kicad_sch fp-lib-table > before
    "$bin" pcb drc --all-track-errors --schematic-parity --severity-all --format json "$@" \
        --output "$name.json" controller.kicad_pcb > "$name.log" 2>&1 || { tail "$name.log";exit 1; }
    shasum -a 256 --quiet -c before
    grep -q 'Found 0 schematic parity issues' "$name.log"
    jq -e '.source=="controller.kicad_pcb" and (.included_severities|sort)==["error","exclusion","warning"] and .unconnected_items==[] and .schematic_parity==[]' "$name.json" >/dev/null
    jq -r --arg name "$name" '[$name,.kicad_version, (.violations|length), (.unconnected_items|length), (.schematic_parity|length), (.ignored_checks|length)]|@tsv' "$name.json" >> "$tmp/drc.tsv"
    echo "$name"
    grep 'Found ' "$name.log"
}
(
    cd trial/result
    config stable 10.0
    jq '.board.design_settings.rule_severities.track_not_centered_on_via="warning"' ../controller.kicad_pro > controller.kicad_pro
    run_drc kicad-cli stable
    jq -e '.kicad_version=="10.0.4" and .violations==[] and (.ignored_checks|map(.key)|sort)==["footprint_filters_mismatch","footprint_type_mismatch","missing_courtyard","tuning_profile_track_geometries"]' stable.json >/dev/null
    cp ../controller.kicad_pro .
)
if test "${2:-}" = --full; then
    : "${dev:?set KICAD_DEV_CLI to the pinned headless executable}"
    echo "920e960f0e9aa45efc496ac3fe1c4151bbe63b3ef70f971913d6b959a7bd6eeb  $dev" | shasum -a 256 --quiet -c -
    build control
    (
        cd control/result
        config adverse 10.99
        run_drc "$dev" broken --refill-zones
        jq -e '(.violations|group_by(.type)|map([.[0].type,length]))==[["clearance",5],["connection_width",1],["shorting_items",4],["solder_mask_bridge",4]]' broken.json >/dev/null
    )
    (
        cd trial/result
        jq '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' ../controller.kicad_pro > controller.kicad_pro
        for mode in saved refill; do
            config "$mode" 10.99
            set --
            if test "$mode" = refill;then set -- --refill-zones;fi
            run_drc "$dev" "$mode" "$@"
            jq -e '.kicad_version=="10.99.0" and .ignored_checks==[] and .violations==[]' "$mode.json" >/dev/null
        done
        cp ../controller.kicad_pro .
    )
    cmp drc.tsv "$here/drc.tsv"
    export HOME="$original_home"
    (config layout 10.0; sh "$here/rules.sh" "$root" "$kpy") &
    layout_pid=$!
    config export 10.0
    cad_status=0
    sh "$here/cad.sh" "$root" || cad_status=$?
    wait "$layout_pid"
    test "$cad_status" = 0
else
    head -2 "$here/drc.tsv" | cmp - drc.tsv
    echo "Replayed stable DRC and stored geometry. Use --full to rerun expanded DRC and CAD."
fi
export HOME="$original_home"
identity
echo 'HOLD. Disconnected fit study. No fabrication outputs.'
