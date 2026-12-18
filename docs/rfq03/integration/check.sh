#!/bin/sh
# Run only against disposable copies. No production board, order or Git ref is updated.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root containing the original worktrees}" && pwd)
test "$#" = 1
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
mfg="$ps/validation-results/08-manufacturing-package/native-21"
ord="$mfg/owner-items/order"
s57="$mfg/board-of-record-s57"
base="$root/hardware/native21-stage15b"
ctrl="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
py=${TEMPER_LAYOUT_PYTHON:-"$HOME/Miniforge3/bin/python3"}
TEMPER_STEP_PYTHON=${TEMPER_STEP_PYTHON:-${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}}
export TEMPER_STEP_PYTHON
native="$here/../native"
src=21be6a71f0bdfcd0c2310209f2662e9b03dd4216
verify() {
    (cd "$root"
     make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../interface/inputs.sha256"
     shasum -a256 --quiet -c "$here/../pairing/inputs.sha256")
    (cd "$mfg"
     shasum -a256 --quiet -c "$here/orders.sha256"
     shasum -a256 --quiet -c "$ord/inputs-s57.sha256"
     cd "$s57" && shasum -a256 --quiet -c SHA256SUMS)
    (cd "$native" && shasum -a256 --quiet -c power.sha256)
}
verify
test -x "$TEMPER_STEP_PYTHON" || { echo 'Set TEMPER_STEP_PYTHON to a Python with OpenCascade.' >&2; exit 1; }
test "$(kicad-cli version)" = 10.0.4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
tmp=$PWD
export KICAD_CONFIG_HOME="$tmp/config"
mkdir -p config/10.0
echo MaximumThreads=3 > config/10.0/kicad_advanced
export here root ps mfg ord s57 base ctrl kpy py native src tmp
for side in section stage15b; do
    if test "$side" = section; then from=$s57; else from=$base; fi
    mkdir "$side"
    cp "$from"/section.kicad_pcb "$from"/section.kicad_sch "$from"/section.kicad_dru \
       "$from"/section.kicad_pro "$from"/fp-lib-table "$from"/native21.kicad_sym "$from"/sym-lib-table "$side/"
done
cp -R "$ps/native-21/candidate-libs" section/
cp -R "$base/candidate-libs" stage15b/
grep '  ./section/' "$native/inputs.sha256" > inputs
cat "$native/stage15b.sha256" >> inputs
shasum -a256 --quiet -c inputs
cp -R section expected
cp -R stage15b cleaned
(cd expected
 patch -s -p1 -F0 -i "$here/../routing/wider.patch"
 patch -s -p1 -F0 -i "$ord/pilot-r5/legend/reference-only.patch"
 patch -s -p1 -F0 -i "$native/u26.patch")
(cd cleaned
 patch -s -p1 -F0 -i "$native/stage15b-study.patch"
 patch -s -p1 -F0 -i "$native/u26.patch")
shasum -a256 --quiet -c - <<'HASHES'
4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b  expected/section.kicad_pcb
736ebc49e1ecaf15918fd1531eec3325682eeed7b086842d1c2e4759478d6ee4  cleaned/section.kicad_pcb
b2ec30dad24bd33f3d78158c41e00d747ca9376fdcaaef1fa72b439af454f287  cleaned/candidate-libs/Converter_ACDC.pretty/Converter_ACDC_MeanWell_IRM-20-xx_THT.kicad_mod
e8467a1a9543be6c71454252d056a19c08bb70709654fcad3d651ee73bd27552  cleaned/fp-lib-table
e8467a1a9543be6c71454252d056a19c08bb70709654fcad3d651ee73bd27552  expected/fp-lib-table
HASHES
for name in stage15b-study s57-combined; do
    for i in 1 2 3; do
        sh "$native/report.sh" section "$native/reports/$name-$i.json" > current
        if test "$i" = 1; then cp current first; else cmp first current; fi
    done
done
echo 'Verified three saved full DRC and parity reports for each pinned study.'
sh "$here/build.sh"
sh "$here/plots.sh"
sh "$here/pins.sh"
shasum -a256 --quiet -c inputs
verify
echo 'Engineering replay only. No revision, wiring, order or power release.'
