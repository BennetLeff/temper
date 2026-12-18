#!/bin/sh
# Reuse the U135 mask, paste and via selector on fresh plots of the moved parts.
set -eu
test -f .scratch && test -f post/trial.native || exit 1
here=$(cd "$(dirname "$0")" && pwd)
source_dir="$here/../stencil"
export KICAD_CONFIG_HOME="$PWD/preparation"
mkdir mask
cp post/trial.nm mask/j7.nm
cp post/trial.native mask/j7.native
cp -R balanced mask/j7
cd mask
(
    cd j7
    kicad-cli pcb export gerbers -l F.Mask,B.Mask,F.Paste,B.Paste -o art/ controller.kicad_pcb >plot.log 2>&1 || { tail plot.log;exit 1; }
    kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o art/ controller.kicad_pcb >>plot.log 2>&1 || { tail plot.log;exit 1; }
)
mkdir -p source/stencil source/mounts
cp "$here/../mounts/artwork.py" source/mounts/
sed 's/("R8", "trial", "moved", "j7")/("j7",)/' "$source_dir/readback.py" >source/stencil/readback.py
python3 -IB source/stencil/readback.py
sed 's/\["R8", "trial", "moved", "j7"\]/["j7"]/' "$source_dir/inspect.rs" >inspect.rs
rustc --edition 2021 -Dwarnings -O inspect.rs -o inspect
./inspect >contacts.tsv 2>summary.txt || { tail -10 summary.txt;exit 1; }
awk 'NR==1 || $1=="j7"' "$source_dir/contacts.tsv" | cmp - contacts.tsv
awk '$1=="j7"' "$source_dir/summary.txt" | cmp - summary.txt
sed 's/^j7[[:space:]]/trial /' summary.txt >../mask.txt
sed 's/^j7/trial/' plots.tsv >../plots.tsv
