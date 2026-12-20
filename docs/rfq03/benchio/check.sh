#!/usr/bin/env bash
# Operate only on fresh copies. Native DRC is separate.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE RETURN_SECTIONS SHEET_MAP_DIR
n=$(cd "$(dirname "$0")" && pwd -P)
d=$(cd "$n/.." && pwd -P)
s=$d/benchproof
h=$d/bench1
root=$(cd "${TEMPER_ROOT:-$d/../../../..}" && pwd -P)
case "${1:-}" in
    --rebuild|--archive) mode=$1;shift;;
    *) echo 'Use --archive or --rebuild and optionally a new output path' >&2;exit 2;;
esac
if test $# = 1;then
    mkdir "$1"
    cd "$1"
else
    test $# = 0
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    cd "$tmp"
fi
guard(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$d";shasum -a256 --quiet -c "$n/parents.sha256";shasum -a256 --quiet -c "$s/parents.sha256")
    for dir in "$s" "$n";do (cd "$dir";shasum -a256 --quiet -c archive.sha256);done
}
guard
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
io(){ "$K" -IB "$@" 2>>io.log || { tail -8 io.log >&2;exit 1; }; }
build(){ rustc --edition 2021 -O -Dwarnings "$1" -o "$2"; }
bash "$h/check.sh" --archive parent
export KICAD_CONFIG_HOME="$PWD/parent/settings"
unzip -q "$s/Temper-Bench1-Copper-Study.zip"
unzip -q "$n/Temper-Bench1-IO-Study.zip"
old=$PWD/Temper-Bench1-Copper-Study
src=$PWD/Temper-Bench1-IO-Study
(cd "$old";shasum -a256 --quiet -c manifest.sha256;shasum -a256 --quiet -c "$s/copper.sha256")
(cd "$src";shasum -a256 --quiet -c manifest.sha256;shasum -a256 --quiet -c "$n/copper.sha256")
diff -r -x START.md -x manifest.sha256 -x section.kicad_pcb parent/shipped/Temper-Bench1-Study "$old"
ln -s parent/Temper-Shutdown-Study Temper-Shutdown-Study
cp -R parent/code code
mkdir code/io
cp "$n"/{ports,parts,probes,harness}.tsv "$h/schedule.rs" code/io/
cp "$d/unified/route.rs" code/
(cd code;for delta in verify router;do patch -s -F0 -p1 -i "$n/$delta.patch";done)
build code/bench1/verify.rs verify
build code/io/schedule.rs schedule
build code/route.rs route
build "$n/rules.rs" rules
mkdir -p recomp/source
cp -R "$old/elec" recomp/source/
(cd recomp/source; patch -s -p1 -F0 -i "$n/source.patch")
diff -r recomp/source/elec "$src/elec"
cp -R "$old" trial
cp parent/board/{domains,prepare.py,place.tsv,bench-place.tsv} trial/
(cd trial
 touch .review .scratch
 patch -s -p1 -F0 -i "$n/library.patch"
 mkdir candidate-libs/TestPoint.pretty
 cp "$n/TestPoint_Pad_D1.0mm.kicad_mod" candidate-libs/TestPoint.pretty/
 ../rules
 cmp section.kicad_dru "$src/section.kicad_dru"
 cp -R ../recomp/source/elec .)
if test "$mode" = --rebuild;then
    (cd recomp; bash "$n/compile.sh" "$root")
    cmp recomp/source/new.tsv "$src/new.tsv"
    cp recomp/source/new.tsv trial/
    cp recomp/source/build/default.net trial/build/
    (cd trial
     io "$n/board.py"
     io prepare.py export >before
     awk -f "$n/targets.awk" "$n/moves.tsv" "$n/probes.tsv" before >geo
     ../route
     cmp route.tsv "$src/route.tsv"
     io prepare.py route
     io "$d/recovery/refill.py" >fill.log
     grep -Fxq 'unconnected 0' fill.log)
else
    cp "$src"/{section.kicad_pcb,section.kicad_sch,native21.kicad_sym,new.tsv,route.tsv} trial/
    cp "$src/build/default.net" trial/build/
fi
mkdir package
(cd package; bash "$n/package.sh" ../trial
 shasum -a256 --quiet -c "$n/archive.sha256")
(cd trial
 io "$h/board.py" check
 io "$n/footprints.py"
 io "$d/recovery/read.py" >dump
 io prepare.py export >placed
 io "$s/drills.py" >drills
 io "$d/recovery/copper.py" --all-copper >polys
 io "$d/recovery/copper.py" >local-polys
 ../parent/width polys |cmp - "$s/widths.txt"
 ../parent/spacing |cmp - "$n/geometry.txt"
 ../parent/examine |cmp - "$s/lands.txt"
 ../parent/copper local-polys |cmp - "$s/local.tsv"
 kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >xml.log 2>&1
 python3 -IB "$d/j4g/export.py" native.xml
 kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >erc.log 2>&1
 { ../verify; ../schedule; } |tee verified.txt
 cmp verified.txt "$n/verified.txt"
 shasum -a256 --quiet -c "$n/copper.sha256")
# Match every inherited warning, then require exactly seven new one-pin labels.
erc(){
 jq -r '.sheets[].violations[]|[.severity,.type,.description, (.items[].description)]|@tsv' "$1" |sort
}
diff -u <(erc parent/board/erc.json) <(erc trial/erc.json) >changes || test $? = 1
grep -E '^[+-][a-z]' changes |cmp - "$n/erc-delta.tsv"
cp parent/board/{place.tsv,prepare.py,domains} "$old/"
(cd "$old";touch .scratch;io prepare.py export >placed;io "$d/recovery/copper.py" --all-copper >polys)
for tool in paths return;do
    "parent/$tool" "$old" trial >both.tsv
    diff -u <(awk 'NR>1&&$1!="trial"{$1="";print}' both.tsv) <(awk 'NR>1&&$1=="trial"{$1="";print}' both.tsv)
    grep -q '^trial' both.tsv
done
bash "$s/build.sh"
RETURN_SECTIONS=tile100 ./sheet trial 0.1 20 |cmp - "$s/new100.tsv"
RETURN_SECTIONS=tile75 ./sheet trial 0.075 20 l_filt n_filt bridge_feed sw_a sw_b bus_p hv_ret |cmp - "$s/new75.tsv"
cmp tile100 "$s/new-0.1.tsv"
cmp tile75 "$s/new-0.075.tsv"
bash "$n/signals.sh"
guard
echo "Bench I/O $mode passed. Native DRC is separate."
