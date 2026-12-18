#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
parent=$(cd "$2" && pwd)
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$parent";shasum -a256 --quiet -c "$here/source.sha256" "$here/../clockstitch/outputs.sha256")
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256")
}
identity
(cd "$root";make hardware-baseline-check;sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export src kpy
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
touch .scratch
cp -R "$parent"/adapters "$parent"/tools "$parent"/layout "$parent"/preparation "$parent"/run-board.sh .
mkdir home docs cache temp evidence balanced
export KICAD_CONFIG_HOME="$work/preparation"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -10 read.log;exit 1; }
}
(
    export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache" variant=balanced
    cd balanced
    cp -R "$src/board/." .
    cp "$parent/balanced/controller.kicad_pcb" .
    cp "$parent/balanced/libs/RF_Module.pretty/ESP32-S3-WROOM-1U.kicad_mod" libs/RF_Module.pretty/
    touch .scratch
    run "$here/edit.py"
    echo "9483ba6e3317d21d3e61cbc6da5e7d0724da226b0d77843b6c2daee83f95bc4c  controller.kicad_pcb" | shasum -a256 --quiet -c -
    shasum -a256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    sed 's/else 25/else 29/;s/1328/1335/g' ../adapters/rtd.py >branch.py
    run branch.py final
    cmp projection.tsv "$here/branches.tsv"
    # shellcheck disable=SC1091
    . ../run-board.sh
)
echo 'U496 verified revised J3 placement, eight projected branches and both KiCad versions.'
cp -R "$parent"/revised "$parent"/refined .
sed 's/("control", "balanced")/("balanced",)/' adapters/offset.py >extract.py
run extract.py "$root/worktrees/ctrl-c51/zapote/controller"
cmp analog.txt "$parent/analog.txt"
for f in all fourth;do
    sed 's/213750000,23561875/213750000,23570875/g' "$parent/$f.rs" >"$f.rs"
    rustc --edition 2021 -Dwarnings -O "$f.rs" -o "$f"
    "./$f" >"$f.tsv"
done
cmp all.tsv fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
run "$parent/planes.py" >planes.tsv
cmp planes.tsv "$parent/post/planes.tsv"
echo 'U497 verified all clock and analog projections against the U357 parent.'
sh "$here/fit.sh" "$root"
for file in budget coverage pivots poses;do cmp "fit/$file.tsv" "$here/$file.tsv"; done
identity
echo 'U498 verified 44 continuous J3 bounds through 0.327 degrees. Manufacturing hold.'
