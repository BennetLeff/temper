#!/usr/bin/env bash
# Rebuild the candidate native project from the shipped ZIP. argv: new-output-directory
# Needs KiCad 10.0.4; reads nothing but tracked files.
set -euo pipefail
export LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd -P)
rfq=$(cd "$here/../.." && pwd -P)
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
[ $# = 1 ] || { echo "usage: build.sh NEW-DIR" >&2; exit 2; }
mkdir "$1"
out=$(cd "$1" && pwd -P)
unzip -q "$rfq/benchio/Temper-Bench1-IO-Study.zip" -d "$out"
mv "$out/Temper-Bench1-IO-Study" "$out/Temper-Bench1-Copper-Study"
cd "$out/Temper-Bench1-Copper-Study"
shasum -a 256 --quiet -c manifest.sha256
cp new.tsv ../shipped-new.tsv
cp section.kicad_pro ../shipped.kicad_pro
patch -s -F0 -p1 -i "$here/source.patch"
# new.tsv is the benchparts part table with only the four gate resistors changed.
awk -F'\t' 'BEGIN{OFS="\t"} $1~/^(R10|R12|R18|R20)$/{$2="CRCW12063R90FKEAHP"} {print}' "$rfq/benchparts/evidence/resolved.tsv" |
    cmp - new.tsv

touch .review
"$K" -IB "$here/edit.py" >../edit.txt 2>../kicad.log
"$K" -IB "$here/l1.py" >>../edit.txt 2>>../kicad.log
"$K" -IB "$here/fit.py" >>../edit.txt 2>>../kicad.log
"$K" -IB "$here/fields.py" ../shipped-new.tsv new.tsv >>../edit.txt 2>>../kicad.log
cp ../shipped.kicad_pro section.kicad_pro
"$K" -IB "$rfq/recovery/refill.py" >../refill.txt 2>>../kicad.log
grep -Fxq 'unconnected 0' ../refill.txt
# Saving from Python rewrites project settings; the rules and severities stay the shipped ones.
cp ../shipped.kicad_pro section.kicad_pro

rm -f .review ./*.lck ./~*.lck
cp "$here/edit.py" "$here/l1.py" "$here/fit.py" "$here/source.patch" .
cat >START.md <<'NOTE'
# HOLD - copper-fix candidate, not released

Temper Bench 1 I/O study with C75, C82, C104 and C108 moved to the U41/U42 output pins
(audit finding P1-1), the L1 footprint corrected to 19.5 mm pin rows, larger lead holes on
Q2/Q3/Q5/Q6, J1, J6, J12, U70 and PS1, pin 1 marks on U70 and PS2, and the current part numbers (including
CRCW12063R90FKEAHP for R10/R12/R18/R20) written into the source, board and schematic.
Do not order from this folder. See docs/rfq03/benchfix/copper/README.md.

Assembly: RV1 leads are staggered as supplied. Hand-form them to 7.5 mm in line without
stressing the disc seal, and check the fitted body against the J1 wire entry.
NOTE
find . -type f ! -name manifest.sha256 | sort | xargs shasum -a 256 >manifest.sha256
