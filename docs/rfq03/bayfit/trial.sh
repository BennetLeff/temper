#!/usr/bin/env bash
# Run from a new, hash-checked temporary workspace created by check.sh.
set -euo pipefail
h=$(cd "$(dirname "$0")" && pwd -P)
u=$h/../unified
r=$h/../recovery
test -f .bayfit && test -f Temper-Unified-Study/placed
for name in verify route layout spacing; do rustc -Dwarnings -O --edition 2021 "$u/$name.rs" -o "$name"; done
rustc -Dwarnings -O --edition 2021 "$r/neck.rs" -o neck
rustc -Dwarnings -O --edition 2021 "$r/copper.rs" -o local-gaps
for pair in 'recovery Temper-PS2-Fit-Study' 'shutdown Temper-Shutdown-Study'; do
    d="$h/../${pair% *}"
    (cd "$d"; shasum -a256 --quiet -c archive.sha256)
    unzip -q "$d/${pair#* }.zip"
    (cd "${pair#* }"; shasum -a256 --quiet -c manifest.sha256)
done
mkdir trial
cd trial
touch .review .scratch
cp -R ../Temper-Unified-Study/{candidate-libs,elec,build,new.tsv,place.tsv,fp-lib-table,sym-lib-table} .
cp ../Temper-PS2-Fit-Study/section.kicad_{pcb,pro,dru} .
cp ../Temper-Shutdown-Study/{pins.tsv,section.kicad_sch,native21.kicad_sym} .
cp "$u"/{prepare.py,harness.tsv} .
patch -s -F0 -p1 -i "$h/placement.patch"
io(){
    "$K" -IB "$@" 2>>../io.log || { tail ../io.log >&2; exit 1; }
}
io prepare.py prepare
python3 -IB "$u/rules.py"
for f in section.kicad_{sch,pro,dru} native21.kicad_sym;do cmp "$f" "../Temper-Unified-Study/$f";done
io prepare.py export >geo
../route
io prepare.py route
io "$r/refill.py" >fill.log
grep -Fxq 'unconnected 0' fill.log
io prepare.py export >placed
io "$r/read.py" >dump
grep -Fxq 'unconnected 0' dump
io "$r/copper.py" --all-copper >polys
io "$r/copper.py" >local-polys
../local-gaps local-polys >gaps.tsv
cmp gaps.tsv "$u/ps2-gaps.tsv"
kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >../xml.log 2>&1
python3 -IB "$u/../j4g/export.py" native.xml
{ ../verify; ../layout; ../neck dump; ../spacing; } |tee results.txt
grep -Fq 'polygons, 0 flagged pairs.' results.txt
shasum -a256 section.kicad_{pcb,pro,dru,sch} route.tsv > trial.sha256
