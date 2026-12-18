#!/bin/sh
# Replay on isolated copies only. The power boards are separate from the three quoted jobs.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root}" && pwd)
ctrl="$root/worktrees/ctrl-c51/zapote"
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
power="$ps/validation-results/08-manufacturing-package/native-21/board-of-record-s57"
r8="$ctrl/controller/evidence/c53-order/standard-vias/board"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
test "$(kicad-cli version)" = 10.0.4
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
sh "$here/report.sh"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir -p src/controller src/tab src/ui src/section src/stage15b
copy_board() {
    for f in "$1.kicad_pcb" "$1.kicad_sch" "$1.kicad_dru" "$1.kicad_pro" fp-lib-table; do
        cp "$2/$f" "src/$3/"
    done
    cp -R "$2/$4" "src/$3/"
}
copy_board controller "$r8" controller libs
for name in ui tab; do copy_board "$name" "$ctrl/ui-board/pcb" "$name" libs; done
copy_board section "$root/hardware/native21-stage15b" stage15b candidate-libs
cp "$root/hardware/native21-stage15b/native21.kicad_sym" "$root/hardware/native21-stage15b/sym-lib-table" src/stage15b/
cp "$power"/section.kicad_* "$power"/fp-lib-table "$power"/sym-lib-table "$power"/native21.kicad_sym src/section/
cp -R "$ps/native-21/candidate-libs" src/section/
verify() {
    (cd src; shasum -a256 --quiet -c "$here/inputs.sha256" && shasum -a256 --quiet -c "$here/stage15b.sha256")
}
verify
seed_config() {
    mkdir -p "$1/10.0"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$1/10.0/"
    echo MaximumThreads=1 > "$1/10.0/kicad_advanced"
    export KICAD_CONFIG_HOME="$1"
}
seed_config "$work/config"
native() {
    "$kpy" -IB "$here/extract.py" "$1" "$2" > raw 2> err || { tail -10 err >&2; exit 1; }
}
catalog() {
    native "$1" library
    awk '$1=="match" {print $1;next}1' raw | sort | uniq -c | awk '{$1=$1;print}'
}
for name in controller ui tab section stage15b; do
    (
        cd "src/$name"
        stem="$name"
        if test "$name" = stage15b; then stem=section; fi
        echo "$name"
        mkdir out
        native "$stem" refill
        cat raw
        catalog "$stem"
        if test "$stem" = section; then
            mkdir "$work/$name-local"
            cp -R candidate-libs "$work/$name-local/"
            cp section.kicad_* fp-lib-table sym-lib-table native21.kicad_sym "$work/$name-local/"
            cd "$work/$name-local"
            patch -s -F0 -p1 -i "$here/u26.patch"
            echo "e8467a1a9543be6c71454252d056a19c08bb70709654fcad3d651ee73bd27552  fp-lib-table" | shasum -a256 --quiet -c -
            echo "local U26 trial"
            catalog "$stem"
            cmp section.kicad_pcb "$work/src/$name/section.kicad_pcb"
        fi
    ) >> checks.txt
done
cat checks.txt
cmp checks.txt "$here/results.txt"
verify
for name in controller ui tab; do
    for state in original refilled; do
        for pass in 1 2 3; do
            (
                tag="$name-$state-$pass"
                seed_config "$work/$tag-config"
                mkdir "$tag"
                cd "$tag"
                cp -R "$work/src/$name/libs" .
                cp "$work/src/$name/"*.kicad_* "$work/src/$name/fp-lib-table" .
                if test "$state" = refilled; then cp "$work/src/$name/out/$name.kicad_pcb" .; fi
                shasum -a256 "$name.kicad_pcb" "$name.kicad_sch" "$name.kicad_pro" "$name.kicad_dru" fp-lib-table > inputs
                kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --format json \
                    --output drc.json "$name.kicad_pcb" > drc.log 2>&1 || { tail -8 drc.log; exit 1; }
                grep -q 'Found 0 schematic parity issues' drc.log
                shasum -a256 --quiet -c inputs
                sh "$here/report.sh" "$name" drc.json > actual
                sh "$here/report.sh" "$name" "$here/reports/$tag.json" > expected
                cmp expected actual
                echo "$tag passed"
            )
        done
    done
done
verify
echo '18 fresh DRC and parity reports verified. Power DRC is a separate check.'
