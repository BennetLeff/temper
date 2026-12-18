#!/bin/sh
# Compare U531 with a private BIAS_GOOD_RB trial. An optional copy is for review only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
board=$(cd "${2:?verified U531 controller directory}" && pwd)
test "$#" = 2 || test "$#" = 3
if test "$#" = 3; then
    case "$3" in /*) test ! -e "$3" && test ! -L "$3" || exit 2;; *) exit 2;; esac
fi
ctrl="$root/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias/board"
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
: "${KICAD_DEV_CLI:?pinned 10.99.0 CLI}"
identity(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$ctrl";shasum -a256 --quiet -c "$here/../placement/rules.sha256")
    (cd "$board";shasum -a256 --quiet -c "$here/../j16gap/trial.sha256"
     sed -e '/  original.pro$/d' -e 's/  expanded$/  controller.kicad_pro/' "$here/../j16parts/sidecars.sha256" |shasum -a256 --quiet -c -)
}
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir -p before after layout tools evidence adapters home cache docs temp config/10.0 config/10.99
for v in 10.0 10.99;do
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "config/$v/"
    echo MaximumThreads=1 >"config/$v/kicad_advanced"
done
export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
export HOME="$work/home" TMPDIR="$work/temp"
export KICAD_CONFIG_HOME="$work/config" KICAD_CACHE_HOME="$work/cache" KICAD_DOCUMENTS_HOME="$work/docs"
test "$(kicad-cli version)" = 10.0.4
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>reader.log || { tail -12 reader.log;exit 1; }
}
# Reproduce the U357 readers and the original front/back courtyard correction.
while read -r _ file;do
    case "$file" in layout/*.py|tools/*.py) cp "$ctrl/$file" "$file";;esac
done <"$here/../placement/rules.sha256"
patch -s -p1 -F0 -i "$here/../placement/back.patch"
sed -e '/^print($/,$d' -e 's/len(holes) == 1/len(holes) <= 1/' -e 's/(0, 125000)/(0, 125000, 130000)/' "$here/../terminals/readback.py" >adapters/project.py
sed -e 's/k.In1_Cu/k.In4_Cu/g' -e 's/all-rings/in4-rings/g' adapters/project.py >adapters/clock.py
grep -E '  (tools|adapters|layout)/' "$here/../j4split/fit.sha256"|shasum -a256 --quiet -c -
for phase in before after;do
    (
        cd "$phase"
        cp -R "$board/libs" "$board/fp-lib-table" "$board/controller.kicad_sch" "$board/controller.kicad_pcb" "$board/controller.kicad_dru" .
        cp "$src/controller.kicad_pro" original.pro
        cp "$board/controller.kicad_pro" expanded
        shasum -a256 --quiet -c "$here/../j16parts/sidecars.sha256"
        cp expanded controller.kicad_pro
        touch .scratch
        if test "$phase" = after;then
            patch -p1 -F0 -s -i "$here/route.patch"
            cp controller.kicad_pcb patched.pcb
            run "$here/../j4split/refill.py"
            if grep -q 'assert .*failed' reader.log;then tail -10 reader.log;exit 1;fi
            cp expanded controller.kicad_pro
            cp "$here/trial.sha256" saved.sha256
        else
            cp "$here/../j16gap/trial.sha256" saved.sha256
        fi
        shasum -a256 --quiet -c saved.sha256
        sh "$here/../j16gap/export.sh"
        kicad-cli pcb export pos --format csv --units mm -o pos.csv controller.kicad_pcb >position.log 2>&1
        kicad-cli pcb export ipcd356 -o pins.net controller.kicad_pcb >ipc.log 2>&1
        sh "$here/../j4split/region.sh" plots/controller-F_Paste.gtp plots/controller-PTH.drl >region
        cmp region "$here/../j4split/u4.txt"
        run "$here/read.py"
        grep '  post/planes.tsv$' "$here/../clockstitch/outputs.sha256"|sed 's@post/@@'|shasum -a256 --quiet -c -
        cmp bounds.tsv "$here/$phase.tsv"
        shasum -a256 --quiet -c saved.sha256
    )
done
cmp before/feedback.tsv "$here/../j16gap/after.tsv"
cmp after/feedback.tsv "$here/feedback.tsv"
echo 'U544 reproduced the U531 projections and located the front gap adjacent to the 3.3 V via.'
run "$here/compare.py"
if LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/compare.py" swap >negative.log 2>&1;then exit 1;fi
grep -q 'AssertionError' negative.log
echo 'U545 verified nine edited strokes, 56 unchanged projections and all nine remaining nominal readback gaps adjacent to vias.'
(
    cd after
    for check in jlc_dfm_check check_layout;do
        run "../layout/$check.py" "$PWD/controller.kicad_pcb" >"$check.out"
    done
    grep '  balanced/layout.txt$' "$here/../j4split/fit.sha256"|sed 's@balanced/layout.txt@check_layout.out@'|shasum -a256 --quiet -c -
    echo '95532136c0b79dfa43aa46b433dad60097d75db145b3b67144f0b98f0e5d924f  ../evidence/layout-check.json'|shasum -a256 --quiet -c -
    jq -e '.status=="PASS" and (.summary|length)==22 and (.summary|all)' ../evidence/layout-check.json >/dev/null
    jq '.vias=1334 | .tracks=5678' "$here/../terminals/dfm.json" >expected
    jq . jlc_dfm_check.out | cmp - expected
    jq -e '.status=="PASS" and .failures==[]' jlc_dfm_check.out >/dev/null
    echo 'All 22 layout checks and DFM passed.'
    sh "$here/../j4split/drc.sh" >drc.log || { tail -12 drc.log;exit 1; }
    sed 's/^U506 /BIAS_GOOD_RB /' drc.log
    shasum -a256 --quiet -c saved.sha256 "$here/../j16parts/sidecars.sha256"
)
identity
if test "$#" = 3;then
    mkdir "$3"
    cp -R after/controller.kicad_pcb after/controller.kicad_sch after/controller.kicad_dru after/libs after/fp-lib-table "$3/"
    cp after/expanded "$3/controller.kicad_pro"
    (cd "$3";shasum -a256 --quiet -c "$here/trial.sha256"
     sed -e '/  original.pro$/d' -e 's/  expanded$/  controller.kicad_pro/' "$here/../j16parts/sidecars.sha256" |shasum -a256 --quiet -c -)
fi
echo 'U546 verified the BIAS_GOOD_RB reroute. Manufacturing remains on hold.'
