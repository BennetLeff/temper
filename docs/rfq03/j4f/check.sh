#!/bin/sh
# Produce a new review copy. Never change an existing project.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Original Temper checkout required}" && pwd)
target=${2:?New build directory required}
py=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
cli=${KICAD_DEV_CLI:-kicad-cli}
case "$("$cli" version)" in 10.0.4|10.99.0) ;; *) exit 1;; esac
test "$(kicad-cli version)" = 10.0.4
verify() {
    (cd "$root"
     make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256"
     shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
}
verify
mkdir "$target"
cd "$target"
export KICAD_CONFIG_HOME="$PWD/settings"
for ver in 10.0 10.99; do
    mkdir -p "settings/$ver"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "settings/$ver/"
    echo MaximumThreads=3 > "settings/$ver/kicad_advanced"
done
sh "$here/base.sh" "$root" board
cp -R board original
rustc --edition 2021 -Dwarnings -O "$here/post_reset.rs" -o post_reset
./post_reset > post_reset.txt
cmp "$here/post_reset.txt" post_reset.txt
rustc --edition 2021 -Dwarnings "$here/placement.rs" -o placement
rustc --edition 2021 -Dwarnings -O "$here/route.rs" -o route
rustc --edition 2021 -Dwarnings "$here/verify.rs" -o verify
cd board
"$py" -IB "$here/kicad.py" prep
"$py" -IB "$here/kicad.py" export >geom
../placement
../route >route.tsv
test -s route.tsv
cmp "$here/route.tsv" route.tsv
"$py" -IB "$here/kicad.py" route
"$py" -IB "$here/kicad.py" refill >fill.log
grep -Fx 'unconnected 0' fill.log
grep '(uuid "' section.kicad_pcb | awk -F'"' '{print $2}' | sort | uniq -d >duplicate-ids
test ! -s duplicate-ids
for version in old new; do
    if [ "$version" = old ]; then file=../original/section.kicad_sch; else file=section.kicad_sch; fi
    kicad-cli sch export netlist --format kicadxml -o "$version.xml" "$file" >"$version.log" 2>&1
    kicad-cli sch erc --exit-code-violations --severity-error -o "$version.errors" "$file" >>"$version.log" 2>&1
    kicad-cli sch erc --severity-all -o "$version.erc" "$file" >>"$version.log" 2>&1
    grep 'ERC messages' "$version.erc"
    grep '    @' "$version.erc" | sort > "$version.labels"
done
test "$(comm -23 old.labels new.labels | wc -l)" -eq 0
comm -13 old.labels new.labels > added.labels
test "$(wc -l < added.labels)" -eq 8
for label in j4_nq_nc j4_buf2_nc j4_buf_nc j4_first_nc j4_ready_nc j4_post1_nc j4_post2_nc v15_selv; do grep -F "Global Label '$label'" added.labels; done
"$py" -IB "$here/extract.py" "$root/hardware/native21-stage15b/section.kicad_pcb" \
    "$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller.kicad_pcb" > pins 2>extract.log
../verify
sh "$here/negative.sh"
shasum -a256 --quiet -c "$here/board.sha256"
if [ "${3:-}" = "--build-only" ]; then verify; echo "Build and ERC only. No DRC."; exit 0; fi
"$cli" pcb drc --all-track-errors --schematic-parity --severity-all --format json -o drc.json section.kicad_pcb >drc.log 2>&1
tail -5 drc.log
jq -e '.violations==[] and .unconnected_items==[] and .schematic_parity==[] and
    (.ignored_checks | map(.key)|sort)==["footprint_filters_mismatch","footprint_type_mismatch","missing_courtyard","track_not_centered_on_via","tuning_profile_track_geometries"]' drc.json
verify
echo "J4-F design study only. No mating, powered test or release."
