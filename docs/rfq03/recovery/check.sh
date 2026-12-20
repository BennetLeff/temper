#!/usr/bin/env bash
# Rebuild in scratch. Never edit a project in the source tree.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE root dest
here=$(cd "$(dirname "$0")" && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tmp=$(cd "$tmp" && pwd -P)
py=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test "$(kicad-cli version)" = 10.0.4
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
export KICAD_CONFIG_HOME="$tmp/config"
mkdir -p "$KICAD_CONFIG_HOME/10.0"
cp "$seed/10.0/"{fp-lib-table,sym-lib-table} "$KICAD_CONFIG_HOME/10.0/"
echo MaximumThreads=3 >"$KICAD_CONFIG_HOME/10.0/kicad_advanced"
cd "$tmp"
name=Temper-PS2-Fit-Study
guard() {
    (cd "$root"; make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256"
     shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
}
case "${1:?--archive or absolute original root}" in
--archive)
    test $# = 1
    (cd "$here";shasum -a256 --quiet -c archive.sha256)
    unzip -q "$here/$name.zip"
    (cd "$name";shasum -a256 --quiet -c manifest.sha256)
    for f in trial.tsv supply.patch START.md; do cmp "$name/$f" "$here/$f"; done
    echo "Rechecking archived copper and compiler tables."
    ;;
*)
    root=$(cd "$1" && pwd -P)
    guard
    if test $# = 2;then mkdir "$2"; dest=$(cd "$2" && pwd -P);else test $# = 1;fi
    mkdir source tools "$name"
    git -C "$root/worktrees/ps-integrate" archive d5b1e9995504f1ee7b6439a57f998d73125b3352:zapote/power-stage-120v -- elec/src ato.yaml tools/circuit_export.py native-21/frozen/default.net native-21/frozen/resolved-components.json |tar -xf - -C source
    (cd source
     shasum -a256 --quiet -c "$here/../j4fowner/inputs.sha256"
     for f in elec/src/*.ato; do cmp "$f" "$root/hardware/native21-stage15b/source/$f";done
     patch -s -F0 -p1 -i "$here/supply.patch"
     cache=${UV_CACHE_DIR:-$(uv cache dir)}
     if test "$(uname)" = Darwin;then cp -cR "$cache" "$tmp/cache";else cp -R "$cache" "$tmp/cache";fi
     export UV_CACHE_DIR="$tmp/cache" UV_TOOL_DIR="$tmp/tools" UV_PYTHON=3.12
     sh "$here/../j4fowner/compile.sh" "$tmp"
     sed -n '/^  (nets/,$p' native-21/frozen/default.net >"../$name/baseline.tsv"
     sed -n '/^  (nets/,$p' build/default.net |cmp - "../$name/baseline.tsv"
     jq -e '.atopile_version=="0.2.69" and (.components|length)==351' resolved.json >/dev/null
     jq -r '.components[]|.attributes|[.designator,.mpn,.footprint]|@tsv' resolved.json|sort >"../$name/compiled.tsv")
    h="$root/hardware/native21-stage15b"
    cp -R "$h"/{candidate-libs,section.kicad_pcb,section.kicad_pro,section.kicad_dru,section.kicad_sch,fp-lib-table,sym-lib-table,native21.kicad_sym} "$name/"
    cp "$here"/{trial.tsv,supply.patch,START.md} "$name/"
    (cd "$name"
     touch .review
     "$py" -IB "$here/read.py" >../original 2>../original.log
     "$py" -IB "$here/layout.py" >../layout.log 2>&1 || { tail ../layout.log;exit 1; }
     "$py" -IB "$here/refill.py" >../fill.log 2>&1 || { tail ../fill.log;exit 1; }
     grep -Fxq 'unconnected 0' ../fill.log
     cmp "$h/section.kicad_dru" section.kicad_dru
     cmp "$h/section.kicad_pro" section.kicad_pro)
    ;;
esac
for program in location verify sections neck copper direction;do
    rustc --edition 2021 -Dwarnings -O "$here/$program.rs" -o "$program"
done
cd "$name"
cmp "$here/MPM30_ReviewOnly.kicad_mod" candidate-libs/Converter_ACDC.pretty/MPM30_ReviewOnly.kicad_mod
shasum -a256 --quiet -c "$here/inputs.sha256"
"$py" -IB "$here/read.py" >dump 2>../read.log
"$py" -IB "$here/copper.py" >copper 2>../poly.log
"$py" -IB "$here/../series/extract.py" section.kicad_pcb >boxes 2>../boxes.log
../location
cmp "$here/location.svg" location.svg
kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >../export.log 2>&1
python3 -IB "$here/../j4g/export.py" native.xml
kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >../erc.log 2>&1
jq -e '[.sheets[].violations[]]|(all(.severity=="warning") and (group_by(.type)|map([.[0].type,length]))==[["ground_pin_not_ground",9],["isolated_pin_label",54]])' erc.json >/dev/null
echo "KiCad ERC: 0 errors, 63 warnings. Native PCB DRC is a separate check."
../verify
cp xml-pins.tsv good
for terminal in PS2.1 PS2.2 PS2.3 PS2.4 J3.1 J3.2 J4.1 J7.1 J8.1 J9.1 J10.1 R5.2 R5.3;do
    awk -F '\t' -v pin="$terminal" 'BEGIN{OFS=FS}$1==pin{$2="wrong"}{print}' good >xml-pins.tsv
    if ../verify >negative.log 2>&1;then exit 1;fi
    grep -Fq "KiCad pin $terminal" negative.log
done
mv good xml-pins.tsv
echo "13 pin changes rejected."
../copper copper >gaps
diff -u "$here/gaps.tsv" gaps
awk '$1=="review" && $3!~/^crbleed/ {exit 1} $4=="PS2." && $7<3.2 {exit 1}' gaps
../sections dump >sections.txt
../neck dump >neck.txt
for f in sections neck;do cmp "$here/$f.txt" "$f.txt";cat "$f.txt";done
if test -f ../original;then
    ../neck ../original >original.txt
    cmp "$here/original.txt" original.txt
fi
../direction |tee direction.txt
cmp "$here/direction.txt" direction.txt
cmp "$here/events.tsv" events.tsv
if test -n "${root:-}";then guard;fi
if test -n "${dest:-}";then
    cp -R candidate-libs section.kicad_{pcb,pro,dru,sch} fp-lib-table sym-lib-table native21.kicad_sym baseline.tsv compiled.tsv START.md trial.tsv supply.patch "$dest/"
    (cd "$dest"; find . -type f ! -name manifest.sha256|sort|while read -r f;do shasum -a256 "$f";done >manifest.sha256)
fi
