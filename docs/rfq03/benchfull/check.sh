#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C TZ=UTC
unset PYTHONOPTIMIZE
here=$(cd "$(dirname "$0")" && pwd -P)
d=$(dirname "$here")
root=$(cd "${TEMPER_ROOT:-$d/../../../..}" && pwd -P)
case ${1:-} in --archive|--rebuild) ;; *) echo 'Use --archive or --rebuild [new output directory]' >&2; exit 2;; esac
if test "$#" = 1; then
    temp=$(mktemp -d)
    trap 'rm -rf "$temp"' EXIT
    set -- "$1" "$temp/work"
fi
test "$#" = 2
mkdir "$2"
cd "$2"
out=$PWD
(cd "$here" && shasum -a 256 --quiet -c inputs.sha256)
bash "$d/benchcam/check.sh" --archive parent
cmp parent/readback/Bench1-Bare-HOLD.zip "$here/Bench1-Bare-HOLD.zip"
base="$root/hardware/native21-stage15b"
mkdir base
cp "$base"/section.kicad_{pro,pcb} base/
(cd "$root" && sh scripts/check_hardware_baseline.sh --board "$out/base/section.kicad_pcb")
export KICAD_CONFIG_HOME="$out/parent/settings"
(cd base;touch .cam-scratch
 "${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}" "$d/benchcam/io_board.py" > ../baseline.geo)
study=parent/Temper-Bench1-IO-Study
cp "$study/new.tsv" source.tsv
cp "$here/evidence/resolved.tsv" .
mkdir -p regen/source
cp -R "$study/elec" regen/source/
(cd regen/source && patch -s -F0 -p1 -i "$here/ldo.patch")
if test "$1" = --rebuild; then
    (cd regen; bash "$d/benchio/compile.sh" "$root")
    cmp regen/source/build/default.net "$study/build/default.net"
    cmp regen/source/new.tsv resolved.tsv
    jq -er '.components[].attributes|select(.mpn=="MIC5233-5.0YM5-TR" and .manufacturer=="Microchip Technology")|.designator' regen/source/resolved.json | sort | cmp - <(printf '%s\n' U3 U37 U38 U39)
    echo 'Atopile rebuilt. Connectivity byte-identical. Four MPN and maker changes.'
fi
for file in Drills.csv Inspection.csv assembly/{Top-review.gtp,Pad-map.csv,Extras.csv,Harness.tsv};do
    cmp "parent/$file" "$here/$file"
done
cp "$here/evidence/stock.tsv" .
cp "$d/interface/endpoints.tsv" .
cp parent/geo "$here/library.tsv" .
cp -R parent/assembly .
cp "$d/benchdfm/catalog.tsv" .
rustc --edition 2021 -Dwarnings "$d/benchdfm/mapping.rs" -o history
./history >/dev/null
cmp Full-review-BOM.csv "$d/benchdfm/Full-review-BOM.csv"
cmp External.csv "$d/benchdfm/External.csv"
gzip -cd "$here/evidence/rotation-audit.csv.gz" > proposal.csv
unzip -q "$here/companion/Temper-RFQ03-QUOTE-ONLY.zip" -d comp
(cd comp;shasum -a 256 --quiet -c CONTENTS.sha256)
rustc --edition 2021 -Dwarnings "$here/assembly.rs" -o derive
./derive
cmp Ports.tsv "$here/Ports.tsv"
for file in Full-BOM.csv Full-CPL.csv Full-inventory.csv Other-processes.csv Placement-review.tsv Sourcing-11.csv Supply.tsv Rail-screen.tsv; do
    cmp "$file" "$here/assembly/$file"
done
# Each trial edits only a separate copy of a real input.
mkdir trial
cp -R assembly comp trial/
cp endpoints.tsv geo baseline.geo resolved.tsv source.tsv Full-review-BOM.csv External.csv library.tsv stock.tsv proposal.csv trial/
(
 cd trial
 refuse(){
    if ../derive >"$1.log" 2>&1;then echo "unexpected acceptance $1" >&2; exit 1; fi
    grep -Fq "$2" "$1.log" || { cat "$1.log" >&2;exit 1; }
    echo "rejected $1"
 }
 sed '/^U37,/s/,180$/,0/' ../proposal.csv > proposal.csv
 refuse old-angle 'proposal disagreement U37'
 cp ../proposal.csv .
 sed '/^U90,/s/,90$/,0/' ../assembly/SMT-CPL.csv > assembly/SMT-CPL.csv
 refuse wrong-buffer 'native anchor U90'
 cp ../assembly/SMT-CPL.csv assembly/
 awk 'BEGIN{FS=OFS="\t"} $1=="p" && $2=="U38" && $3=="3" {$11="n_ha"} {print}' ../geo > geo
 refuse changed-enable 'rail topology U38'
 cp ../geo .
 awk 'BEGIN{FS=OFS="\t"} $1=="C219988" {x=$5;$5=$6;$6=-x} {print}' ../library.tsv > library.tsv
 refuse rotated-regulator 'MIC orientation'
 cp ../library.tsv .
 awk 'BEGIN{FS=OFS="\t"} $1=="C219988" {$4=19} {print}' ../stock.tsv > stock.tsv
 refuse missing-shortage 'sourcing list drift MIC5233'
 cp ../stock.tsv .
 sed 's/^J4,1,bias_good,/J4,1,v15_selv,/' ../assembly/Pad-map.csv > assembly/Pad-map.csv
 refuse legacy-supply 'J4.1 voltage domain'
 sed 's/^U88,6,ct_active,/U88,6,ct_trial,/' ../assembly/Pad-map.csv > assembly/Pad-map.csv
 refuse bypass-direct-trip 'safety net U88.6'
)
bash "$here/pack.sh" full.zip
cmp full.zip "$here/Temper-Bench1-Full-HOLD.zip"
unzip -q full.zip -d packet
(cd packet && shasum -a 256 --quiet -c CONTENTS.sha256)
echo "Full $1 replay passed. Supplier preview required. No manufacture or power release."
