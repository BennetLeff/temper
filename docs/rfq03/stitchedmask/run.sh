#!/bin/sh
# Reuse the pinned KiCad X2 and Excellon readers on the actual trial plots.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
a=$1
b=$2
mkdir -p source/stencil source/mounts
cp "$here/../mounts/artwork.py" source/mounts/
sed -e 's/("R8", "trial", "moved", "j7")/("before", "after")/' \
    -e 's/"F_Paste.gtp", "B_Paste.gbp", //' "$here/../stencil/readback.py" >source/stencil/readback.py
mkdir before after
cp "$a/plots/oblong/controller.kicad_pcb" before/
cp "$b/plotted/controller.kicad_pcb" after/
ln -s "$a/plots/oblong/art" before/art
ln -s "$b/plotted/art" after/art
cmp "$a/oblong/balanced/controller.kicad_pcb" before/controller.kicad_pcb
cmp "$b/balanced/controller.kicad_pcb" after/controller.kicad_pcb
python3 -IB source/stencil/readback.py
grep -v '^Paste' "$a/plots/rim.art" |cmp - before.art
cp "$a/plots/rim.nm" before.nm
cp "$here/../clockstitch/sites.tsv" "$here/study.rs" .
sed -n '/^sed /p' "$here/../maskerror/run.sh" >geometry.sh
here="$here/../maskerror" sh -eu geometry.sh
rustc --edition 2021 -O -Dwarnings -C overflow-checks=yes study.rs -o study
./study >limits.tsv
# Apply the unchanged algorithm to actual U357 drills and openings.
cp after/controller.kicad_pcb .
cp after.art rim.art
sed -i.bak 's/1328/1335/' native.rs
sed 's/1328/1335/' "$here/../maskerror/error.rs" >error.rs
rustc --edition 2021 -O -Dwarnings -C overflow-checks=yes error.rs -o solve
./solve >envelope.tsv
for table in envelope.tsv tradeoff.tsv exposure.tsv;do
    cmp "$table" "$here/../maskerror/$table"
done
