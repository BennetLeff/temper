#!/bin/sh
# Compare U561 with a private J3 diode trial. An optional copy is for review only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
board=$(cd "${2:?verified U561 controller directory}" && pwd)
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
    (cd "$board";shasum -a256 --quiet -c "$here/../sourceboard/trial.sha256" "$here/../sourceboard/library.sha256"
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
# U496 branch reader with the U506 counts. Retain all three coverage tests.
sed -e 's/else 2) and all(/else 29) and all(/' -e 's/1329/1334/g' \
    -e 's/areas\[1\] == 0/areas[1] == areas[2] == 0/' "$here/../underside/measure.py" >adapters/branch.py
echo '4750a492229577a24b6c06b436b2d12fe36510aa530e8f9b727ff9b35768b78d  adapters/branch.py'|shasum -a256 --quiet -c -
for phase in before after;do
    (
        cd "$phase"
        cp -R "$board/Ctl.kicad_sym" "$board/sym-lib-table" "$board/libs" "$board/fp-lib-table" "$board/controller.kicad_sch" "$board/controller.kicad_pcb" "$board/controller.kicad_dru" .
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
            cp "$here/../sourceboard/trial.sha256" saved.sha256
        fi
        shasum -a256 --quiet -c saved.sha256 "$here/../sourceboard/library.sha256"
        run ../adapters/branch.py final
        sh "$here/../j16gap/export.sh"
        kicad-cli pcb export pos --format csv --units mm -o pos.csv controller.kicad_pcb >position.log 2>&1
        kicad-cli pcb export ipcd356 -o pins.net controller.kicad_pcb >ipc.log 2>&1
        sh "$here/../j4split/region.sh" plots/controller-F_Paste.gtp plots/controller-PTH.drl >region
        cmp region "$here/../j4split/u4.txt"
        run "$here/../biasroute/read.py"
        grep '  post/planes.tsv$' "$here/../clockstitch/outputs.sha256"|sed 's@post/@@'|shasum -a256 --quiet -c -
        cmp bounds.tsv "$here/../biasroute/after.tsv"
        cmp feedback.tsv "$here/../biasroute/feedback.tsv"
        shasum -a256 --quiet -c saved.sha256 "$here/../sourceboard/library.sha256"
    )
done
cmp before/projection.tsv "$here/../j3gap/branches.tsv"
cmp after/projection.tsv "$here/branches.tsv"
echo 'U598 verified eight J3 branches through +0.175 mm and 56 analog and clock projections plus eight feedback records.'
run "$here/compare.py"
run "$here/openings.py" >openings.tsv
cmp openings.tsv "$here/openings.tsv"
echo 'All 16 nominal rear gaps against 1,334 via drills held or increased.'
echo 'U599 verified two diode translations and four endpoints against placements, IPC, Gerbers and drills. Three mutations rejected.'
(
    cd after
    for check in jlc_dfm_check check_layout;do
        run "../layout/$check.py" "$PWD/controller.kicad_pcb" >"$check.out"
    done
    grep '  balanced/layout.txt$' "$here/../j4split/fit.sha256"|sed 's@balanced/layout.txt@check_layout.out@'|shasum -a256 --quiet -c -
    echo '00d31e231dc0789bdb50af08fe05d045123635b201eb41d2bfde1c753b73f485  ../evidence/layout-check.json'|shasum -a256 --quiet -c -
    jq -e '.status=="PASS" and (.summary|length)==22 and (.summary|all)' ../evidence/layout-check.json >/dev/null
    jq '.vias=1334 | .tracks=5678' "$here/../terminals/dfm.json" >expected
    jq . jlc_dfm_check.out | cmp - expected
    jq -e '.status=="PASS" and .failures==[]' jlc_dfm_check.out >/dev/null
    echo 'All 22 layout checks and DFM passed.'
    sh "$here/../j4split/drc.sh" >drc.log || { tail -12 drc.log;exit 1; }
    sed 's/^U506 /J3 diodes /' drc.log
    shasum -a256 --quiet -c saved.sha256 "$here/../j16parts/sidecars.sha256" "$here/../sourceboard/library.sha256"
)
identity
if test "$#" = 3;then
    mkdir "$3"
    cp -R after/controller.kicad_pcb after/controller.kicad_sch after/controller.kicad_dru after/libs after/fp-lib-table after/Ctl.kicad_sym after/sym-lib-table "$3/"
    cp after/expanded "$3/controller.kicad_pro"
    (cd "$3";shasum -a256 --quiet -c "$here/trial.sha256" "$here/../sourceboard/library.sha256"
     sed -e '/  original.pro$/d' -e 's/  expanded$/  controller.kicad_pro/' "$here/../j16parts/sidecars.sha256" |shasum -a256 --quiet -c -)
fi
echo 'U600 verified both 0.080 mm moves on the compiled controller. Keep J4 disconnected and manufacturing on hold.'
