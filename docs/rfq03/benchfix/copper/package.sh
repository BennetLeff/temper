#!/usr/bin/env bash
# Build the two HOLD ZIPs. argv: new-output-directory
#
# Rerun with a different BOM/CPL choice without touching any file:
#   CHOOSE="u71=dwer buffer=dbvr gate=crcw1" bash package.sh /tmp/out
# Start from a newer base pair (its C75/C82/C104/C108 rows are rewritten from the candidate board):
#   BASE_BOM=path.csv BASE_CPL=path.csv bash package.sh /tmp/out
set -euo pipefail
export LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd -P)
rfq=$(cd "$here/../.." && pwd -P)
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
BASE_BOM=${BASE_BOM:-$rfq/benchparts/assembly/Full-BOM.csv}
BASE_CPL=${BASE_CPL:-$rfq/benchparts/assembly/Full-CPL.csv}
CHOOSE=${CHOOSE:-u71=dwer buffer=dbvr gate=crcw1}
[ $# = 1 ] || { echo "usage: package.sh NEW-DIR" >&2; exit 2; }
mkdir "$1"
out=$(cd "$1" && pwd -P)
mkdir -p "$out/review/assembly"

bash "$here/build.sh" "$out/build"
project=$out/build/Temper-Bench1-Copper-Study
bash "$here/export.sh" "$project" "$out/cam"

# Control: the same commands on the shipped board must reproduce the released Gerbers and drills.
unzip -q "$rfq/benchio/Temper-Bench1-IO-Study.zip" -d "$out/shipped"
bash "$here/export.sh" "$out/shipped/Temper-Bench1-IO-Study" "$out/control"
unzip -p "$rfq/benchparts/Temper-Bench1-Parts-HOLD.zip" Bench1-Bare-HOLD.zip >"$out/released.zip"
unzip -q "$out/released.zip" -d "$out/released"
diff -r "$out/released" "$out/control/fab"
for f in "$out"/cam/fab/*; do
    cmp -s "$f" "$out/control/fab/${f##*/}" && echo "same     ${f##*/}" || echo "changed  ${f##*/}"
done >"$out/review/Gerber-changes.txt"

a=$out/review/assembly
base=$out/base
mkdir "$base"
cp "$BASE_BOM" "$base/BOM.csv"
"$K" -IB "$here/cpl.py" "$project/section.kicad_pcb" "$BASE_CPL" "$base/CPL.csv" 2>"$out/cpl.log"
rustc --edition 2021 -D warnings -O "$rfq/benchfix/sourcing/override.rs" -o "$out/override"
choose=()
for c in $CHOOSE; do choose+=(--choose "$c"); done
"$out/override" apply --bom "$base/BOM.csv" --cpl "$base/CPL.csv" "${choose[@]}" \
    --out-bom "$a/Candidate-BOM.csv" --out-cpl "$a/Candidate-CPL.csv" >"$a/Override-report.txt"
"$out/override" verify --bom "$a/Candidate-BOM.csv" --cpl "$a/Candidate-CPL.csv" >/dev/null
# One truth for the gate resistors: the BOM row must name the part that source and board name.
gate=$(awk -F'\t' '$1=="R10"{print $2}' "$project/new.tsv")
grep -Fq "$gate,\"R10,R12,R18,R20\"," "$a/Candidate-BOM.csv" || {
    echo "BOM and board disagree on R10/R12/R18/R20 (board: $gate); change the source instead" >&2; exit 1; }
cp "$out/cam/front.gtp" "$a/front.gtp"

cat >"$a/Assembly-notes.md" <<'NOTE'
# Hand assembly notes (HOLD candidate)

- RV1: the leads are staggered as supplied (1.5 to 4.0 mm) and the holes are in one line. Hand-form
  them to 7.5 mm in line without stressing the disc seal, and check the fitted body against the J1
  wire entry.
- U70 and PS2: pin 1 is marked on the silk. U70 also fits reversed; check the mark before soldering.
- PS1 and PS2: test-fit a sample. The maker's drawing tolerance is larger than the play in the holes.
NOTE

cat >"$out/review/HOLD.md" <<NOTE
# HOLD - do not order

Candidate: C75, C82, C104, C108 moved to the U41/U42 output pins (audit finding P1-1); L1 footprint
corrected to 19.5 mm pin rows; lead holes enlarged on Q2/Q3/Q5/Q6 (1.8), J1 (1.4), J6 (1.5),
J12 (1.0), U70 (1.15) and PS1 (1.9 mm); pin 1 marks on U70 and PS2; R10/R12/R18/R20 are CRCW12063R90FKEAHP.
Not released. No supplier placement preview, no built board.

assembly/Candidate-BOM.csv and Candidate-CPL.csv are the base pair with the four moved placements,
after sourcing/override.rs with: $CHOOSE. Other u71/buffer variants change CPL angles: rerun
package.sh with CHOOSE, never edit a CSV by hand. Hand fitting: see assembly/Assembly-notes.md.
NOTE

pack() { # dir zip
    find "$1" -type f -exec touch -t 202612210000.00 {} +
    (cd "$1" && find . -type f | sort | zip -X -q "$2" -@)
}
pack "$out/cam/fab" "$out/review/Bench1-Bare-HOLD.zip"
(cd "$out/review" && find . -type f ! -name CONTENTS.sha256 | sort | xargs shasum -a 256 >CONTENTS.sha256)
pack "$out/review" "$out/Temper-Bench1-Copper-Fix-HOLD.zip"
pack "$out/build" "$out/unused.zip" && rm "$out/unused.zip"
(cd "$out/build" && find Temper-Bench1-Copper-Study -type f | sort | zip -X -q "$out/Temper-Bench1-Copper-Study-HOLD.zip" -@)
(cd "$out" && shasum -a 256 Temper-Bench1-Copper-Fix-HOLD.zip Temper-Bench1-Copper-Study-HOLD.zip)
