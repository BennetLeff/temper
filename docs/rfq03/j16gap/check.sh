#!/bin/sh
set -eu
export LC_ALL=C
dir=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original root}" && pwd)
board=$(cd "${2:?corrected U528 directory}" && pwd)
parent=$(cd "${parent:?export the U357 directory}" && pwd)
here="$dir/../j4split"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export parent root here kpy
identity(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$dir/../originals.sha256")
    (cd "$dir";shasum -a256 --quiet -c results.sha256)
    (cd "$parent";shasum -a256 --quiet -c "$dir/../clockstitch/outputs.sha256" "$here/fit.sha256")
    (cd "$board";shasum -a256 --quiet -c "$dir/../j16parts/corrected.sha256" "$dir/../j16parts/sidecars.sha256")
}
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir -p before/balanced after/balanced config/10.0 config/10.99
export KICAD_CONFIG_HOME="$work/config" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
for v in 10.0 10.99;do
    for table in kicad_advanced fp-lib-table sym-lib-table;do cp "$parent/preparation/10.0/$table" "config/$v/";done
done
for phase in before after;do
    (
        cd "$phase"
        cp -R "$parent/adapters" .
        (
            cd balanced
            cp -R "$board/libs" "$board/fp-lib-table" "$board/expanded" "$board/original.pro" .
            cp "$board/controller.kicad_pcb" "$board/controller.kicad_dru" "$board/controller.kicad_sch" .
            cp expanded controller.kicad_pro
            touch .scratch
            if test "$phase" = after;then
                patch -s -p1 -F0 -i "$dir/bend.patch"
                LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/refill.py" >fill.log 2>&1 || { tail -6 fill.log; exit 1; }
                if grep -q 'assert .*failed' fill.log;then exit 1;fi
                cp expanded controller.kicad_pro
                cp "$dir/trial.sha256" saved.sha256
            else
                cp "$dir/../j16parts/corrected.sha256" saved.sha256
            fi
            shasum -a256 --quiet -c saved.sha256
            sh "$dir/export.sh"
            sh "$here/region.sh" plots/controller-F_Paste.gtp plots/controller-PTH.drl >region
            cmp region "$here/u4.txt"
        )
        sh "$here/planes.sh"
        sh "$dir/measure.sh"
        cmp bounds.tsv "$dir/$phase-bounds.tsv"
        cmp feedback.tsv "$dir/$phase.tsv"
        (cd balanced;shasum -a256 --quiet -c saved.sha256)
    )
done
cmp before/planes.tsv after/planes.tsv
cmp before/balanced/projection.tsv after/balanced/projection.tsv
rustc -Dwarnings --edition 2021 "$dir/check.rs" -o verify
./verify
if ./verify swap >swap.log 2>&1;then exit 1;fi
grep -q 'panicked' swap.log
(cd after/balanced
 sh "$here/drc.sh" >runs.log || { tail -10 runs.log;exit 1; }
 sed 's/^U506 /U531 /' runs.log)
identity
echo 'U531 verified the J16 bend. Nominal nonterminal gaps fell from one to zero. Hold remains.'
