#!/usr/bin/env bash
# Create only in a new output directory. No writes to the KiCad source or archive.
set -euo pipefail
export LC_ALL=C TZ=UTC
unset PYTHONOPTIMIZE
n=$(cd "$(dirname "$0")" && pwd -P)
b=$n/../benchio
root=$(cd "${TEMPER_ROOT:-$n/../../../../..}" && pwd -P)
test "$#" = 2
case "$1" in --archive|--rebuild) mode=$1;; *) exit 2;; esac
mkdir "$2"
cd "$2"
out=$PWD
guard(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$b";shasum -a 256 --quiet -c "$n/inputs.sha256";shasum -a 256 --quiet -c archive.sha256)
}
guard
bash "$b/drc.sh" --saved
test "$(kicad-cli version)" = 10.0.4
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
if test "$mode" = --rebuild;then
    bash "$b/check.sh" --rebuild parent
    jq -r '.components[].attributes|[.manufacturer,.mpn]|@tsv' parent/recomp/source/resolved.json | sort -u |cmp - "$n/makers.tsv"
fi
unzip -q "$b/Temper-Bench1-IO-Study.zip"
src=$out/Temper-Bench1-IO-Study
identity(){
    (cd "$src";shasum -a 256 --quiet -c manifest.sha256;shasum -a 256 --quiet -c "$b/copper.sha256")
}
identity
mkdir -p raw fab assembly settings/10.0
export KICAD_CONFIG_HOME="$out/settings"
prefs=${KICAD_TABLES:-$HOME/Library/Preferences/kicad/10.0}
cp "$prefs"/{fp-lib-table,sym-lib-table} settings/10.0/
echo MaximumThreads=3 >settings/10.0/kicad_advanced
cp "$n/makers.tsv" "$src/new.tsv" .
rustc --edition 2021 -O -Dwarnings "$n/contract.rs" -o contract
(
 cd "$src"
 touch .cam-scratch
 "$K" -IB "$n/io_board.py" >../geo
 kicad-cli sch export netlist --format kicadxml -o ../native.xml section.kicad_sch
 kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts,F.Paste,B.Paste \
    --subtract-soldermask --precision 6 -o "$out/raw/" section.kicad_pcb
 kicad-cli pcb export drill --format excellon --drill-origin absolute --excellon-zeros-format decimal --excellon-oval-format route \
    --excellon-units mm --excellon-separate-th --generate-report --report-path "$out/drill.rpt" -o "$out/raw/" section.kicad_pcb
 kicad-cli pcb export pos --format csv --units mm --exclude-dnp -o ../native.csv section.kicad_pcb
 kicad-cli pcb export pos --format csv --units mm --exclude-dnp --smd-only -o ../smd.csv section.kicad_pcb
 "$K" -IB "$n/io_board.py" --negative >../wrong
) >cli.log 2>&1
test -s "$src/wrong.kicad_pcb"
identity
python3 -IB "$n/../j4g/export.py" native.xml
# Only volatile KiCad timestamps in comments and attributes are removed.
for path in raw/*;do
    case "$path" in
        *.gbrjob) continue;;
        *.gtp) dest=front.gtp;;
        *.gbp) dest=back.gbp;;
        *.drl|*.g[1-2]|*.g[bt][los]|*.gm1) dest=fab/${path##*/};;
        *) echo "Unexpected plot $path" >&2; exit 1;;
    esac
    sed -e '/^%TF\.CreationDate,/d' -e '/^G04 Created by KiCad .* date 20/d' \
        -e '/^; #@! TF\.CreationDate,/d' -e '/^; DRILL file KiCad .* date 20/d' "$path" >"$dest"
done
test "$(ls -1 fab |wc -l)" -eq 11
./contract geo |tee Checks.txt
# A failed process alone is insufficient. Match each intended diagnosis.
reject(){
    if ./contract "$1" >"$2.log" 2>&1;then echo "Accepted $2";exit 1;fi
    grep -Fq "$3" "$2.log" || { cat "$2.log";exit 1; }
    echo "Rejected $2 ($3)"
}
reject wrong PCB-U88.6 'board/XML mismatch at U88.6'
mkdir negative
(
 cd negative
 cp -R ../fab .
 for file in ../{contract,geo,makers.tsv,new.tsv,xml-pins.tsv,native.csv,smd.csv,front.gtp,back.gbp};do ln -s "$file";done
 sed -i.bak 's/^X146.25Y-11.85$/X146.25Y-12.85/' fab/section-NPTH.drl
 reject geo PS2-shift 'drill mismatch NPTH'
 mv fab/section-NPTH.drl.bak fab/section-NPTH.drl
 mkdir assembly
 sed '/^"U88",/d' ../smd.csv >truncated
 mv -f truncated smd.csv
 reject geo missing-U88 'missing placement'
)
cp native.csv assembly/All-anchors.csv
cp "$n"/{Assembly.md,Land-review.md,Catalog.tsv,Extras.csv} assembly/
cp "$b/harness.tsv" assembly/Harness.tsv
mkdir Bench1-Review
cp -R assembly Checks.txt Drills.csv Inspection.csv "$n"/{HOLD.md,Fabrication.md} Bench1-Review/
pack(){
    find . -type f -exec touch -t 202612200000.00 {} +
    find . -type f |sort|zip -X -q "$1" -@
}
(cd fab;pack ../Bench1-Review/Bench1-Bare-HOLD.zip)
(cd Bench1-Review;find . -type f |sort|xargs shasum -a 256 >../manifest.sha256;cp ../manifest.sha256 .
 shasum -a 256 --quiet -c manifest.sha256
 pack ../Temper-Bench1-Order-Review.zip)
unzip -q Temper-Bench1-Order-Review.zip -d readback
(cd readback;shasum -a 256 --quiet -c manifest.sha256;unzip -q Bench1-Bare-HOLD.zip -d manufacturing)
diff -r fab readback/manufacturing
identity
guard
shasum -a 256 Temper-Bench1-Order-Review.zip
