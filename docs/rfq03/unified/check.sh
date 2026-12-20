#!/usr/bin/env bash
# Reproduce the board from two prior hash-verified studies, or recheck saved copper.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE root dest
here=$(cd "$(dirname "$0")" && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tmp=$(cd "$tmp" && pwd -P)
cd "$tmp"
test "$(kicad-cli version)" = 10.0.4
py=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
seed=${KICAD_CONFIG_HOME:-$HOME/Library/Preferences/kicad}
export KICAD_CONFIG_HOME="$tmp/config"
mkdir -p config/10.0
cp "$seed/10.0/"{fp-lib-table,sym-lib-table} config/10.0/
echo MaximumThreads=3 >config/10.0/kicad_advanced
guard(){
    (cd "$root";make hardware-baseline-check
    shasum -a256 --quiet -c "$here/../originals.sha256"
    shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
}
load(){
    (cd "$1";shasum -a256 --quiet -c archive.sha256)
    unzip -q "$1/$2.zip"
    (cd "$2";shasum -a256 --quiet -c manifest.sha256)
}
load "$here/../shutdown" Temper-Shutdown-Study
load "$here/../recovery" Temper-PS2-Fit-Study
a=$tmp/Temper-Shutdown-Study
b=$tmp/Temper-PS2-Fit-Study
name=Temper-Unified-Study
mkdir source
cp -R "$a/elec" source/
(cd source;shasum -a256 --quiet -c "$here/../shutdown/source.sha256";patch -s -F0 -p1 -i "$here/source.patch")
(cd source;shasum -a256 --quiet -c "$here/source.sha256")
case "${1:?--archive or original root}" in
--archive)
    test $# = 1
    load "$here" "$name"
    diff -r source/elec "$name/elec"
    cp -R "$name"/{new.tsv,build} source/
    ;;
*)
    root=$(cd "$1" && pwd -P)
    if test $# = 2;then mkdir "$2";dest=$(cd "$2" && pwd -P);else test $# = 1;fi
    guard
    bash "$here/compile.sh" "$root"
    ;;
esac
for p in verify route layout thermal spacing;do
    rustc -Dwarnings --edition 2021 -O "$here/$p.rs" -o "$p"
done
rustc -Dwarnings --edition 2021 -O "$here/../recovery/neck.rs" -o neck
./thermal |cmp - "$here/thermal.txt"
mkdir draft
cd draft
touch .scratch .review
cp -R "$a"/{candidate-libs,section.kicad_sch,native21.kicad_sym,sym-lib-table,fp-lib-table,pins.tsv} .
cp "$b"/{section.kicad_pcb,section.kicad_pro,section.kicad_dru} .
cp "$here/"*_Link_ReviewOnly.kicad_mod candidate-libs/temper.pretty/
cp "$here/R_2512_6332Metric.kicad_mod" candidate-libs/Resistor_SMD.pretty/
cp "$here/../recovery/MPM30_ReviewOnly.kicad_mod" candidate-libs/Converter_ACDC.pretty/
cp ../source/new.tsv .
mkdir build
cp ../source/build/default.net build/
cp "$here"/{START.md,harness.tsv,source.patch,place.tsv} .
cp -R ../source/elec .
io(){
    "$py" -IB "$here/prepare.py" "$1" 2>../io.log || { tail -10 ../io.log >&2;exit 1; }
}
io prepare
python3 -IB "$here/rules.py"
io export >geo
../route
if test -n "${root:-}";then
    io route
    "$py" -IB "$here/../recovery/refill.py" >../fill.log 2>&1 || { tail -10 ../fill.log;exit 1; }
    grep -Fxq 'unconnected 0' ../fill.log || { tail -2 ../fill.log;exit 1; }
else
    for f in section.kicad_{pro,dru,sch} native21.kicad_sym sym-lib-table fp-lib-table route.tsv START.md harness.tsv source.patch place.tsv;do
        cmp "$f" "../$name/$f"
    done
    diff -r candidate-libs "../$name/candidate-libs"
    cp "../$name/section.kicad_pcb" .
fi
io export >placed
"$py" -IB "$here/../recovery/copper.py" --all-copper >polys 2>../poly.log
rustc -Dwarnings --edition 2021 -O "$here/../recovery/copper.rs" -o ../local-gaps
"$py" -IB "$here/../recovery/copper.py" >local-polys 2>../local-poly.log
../local-gaps local-polys >ps2-gaps.tsv
diff -u "$here/ps2-gaps.tsv" ps2-gaps.tsv
diff -u <(grep "^review" "$here/../recovery/gaps.tsv") <(grep "^review" ps2-gaps.tsv)
test "$(grep -c "^review" ps2-gaps.tsv)" = 16
echo "16 inherited tank spacing warnings in the local 5 mm screen. Hold."
../spacing |tee geometry.txt
diff -u "$here/geometry.txt" geometry.txt
shasum -a256 --quiet -c "$here/copper.sha256"
"$py" -IB "$here/../recovery/read.py" >dump 2>../read.log
kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >../exp.log 2>&1
python3 -IB "$here/../j4g/export.py" native.xml
kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >../erc.log 2>&1
jq -e '[.sheets[].violations[]]|(all(.severity=="warning") and (group_by(.type)|map([.[0].type,length]))==[["footprint_link_issues",2],["ground_pin_not_ground",12],["isolated_pin_label",60]])'  erc.json >/dev/null
echo "ERC 0 errors, 74 warnings. Run drc.sh separately for native PCB rules and parity."
{ ../verify; ../layout; ../neck dump; } |tee verified.txt
diff -u "$here/verified.txt" verified.txt
cmp "$here/layout.svg" layout.svg
cmp "$here/added.tsv" added.tsv
if test -n "${root:-}";then guard;fi
if test -n "${dest:-}";then
    cp -R candidate-libs section.kicad_{pro,dru,sch,pcb} native21.kicad_sym sym-lib-table fp-lib-table elec build new.tsv route.tsv START.md harness.tsv source.patch place.tsv "$dest/"
    (cd "$dest";find . -type f ! -name manifest.sha256|sort|while read -r f;do shasum -a256 "$f";done >manifest.sha256)
fi
