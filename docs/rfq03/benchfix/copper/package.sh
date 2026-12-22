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
- H2 to H7: nylon screws, nylon washers (7 mm or smaller) and nylon standoffs only. Live copper is
  0.5 mm outside a 7 mm washer at H6, under solder mask only, and 1.2 to 1.9 mm from the H4 and H6
  hole walls on the inner layers.
- Heatsink: live copper reaches 0.6 mm from the top board edge. Keep the sink at least 4 mm clear of
  the board, or fit an insulating film. Every FET tab is live: use a separate insulator and shoulder
  bush on each.
- BR1: its face sits 0.47 mm behind the FET tab plane. Shim it or give it its own sink. Do not pull it
  forward with the screw; torque 5 in-lb at most.
- L1: the holes are 3.0 mm for 2.0 mm leads. Support the 90 g choke mechanically before soldering, and
  inspect the solder fill on all four pins.
- J3 and PS2: a mated J3 plug clears the PS2 body by only about 0.2 mm nominal. Try the plug with PS2 in
  place before soldering either.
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

Before ordering: the default buffer (SN74LVC1G17DBVR) had no confirmed stock on 21 December 2026. For the
stocked small reel use CHOOSE="u71=... buffer=dbvt gate=crcw1". Check pin 1 of U71 and all 11 buffers in
the supplier preview: the library drawings of the variants differ by 90 degrees.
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
