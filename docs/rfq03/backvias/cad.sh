#!/bin/sh
# Run inside the backvias scratch directory after the routed board and position export.
set -eu
test -f .scratch && test -f balanced/.scratch && test -f ../j7/balanced/controller.kicad_pcb || exit 1
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
identity(){
    (cd "$here"; shasum -a 256 --quiet -c cad.sha256)
    (cd "$here/../j3fit"; shasum -a 256 --quiet -c results.sha256)
    (cd "$here/../offset"; shasum -a 256 --quiet -c results.sha256)
    (cd "$here/../offset/chassis"; shasum -a 256 --quiet -c results.sha256)
    (cd ../j7/balanced; shasum -a 256 --quiet -c saved.sha256)
}
identity
(cd balanced; shasum -a 256 --quiet -c saved.sha256)
# Reuse the U141 exporter and budget without changing the displacement threshold.
# Check the additional three X shifts on both bounds of the re-exported solids.
mkdir -p compare/offset compare/j3fit
cp "$here/../j3fit/cad.sh" "$here/../j3fit/budget.rs" compare/j3fit/
sed -e '/^    shift = (/i\
    dx = {"C42": 0.550, "C43": 0.620, "C44": 0.620}.get(ref, 0)
' -e 's/abs(a - b - (shift/abs(a - b + (dx if i in (0, 3) else 0) - (shift/' \
    -e '/^# For any/,$d' "$here/../offset/solids.py" >compare/offset/solids.py
cat "$here/diagonal.py" >>compare/offset/solids.py
sh compare/j3fit/cad.sh "$root"
rustc --edition 2021 -Dwarnings "$here/diagonal.rs" -o diagonal
./diagonal >diagonal.tsv
cmp bodies.tsv "$here/bodies.tsv"
cmp diagonal.tsv "$here/diagonal.tsv"
cmp budget.tsv "$here/../j3fit/budget.tsv"
sh "$here/../j3fit/chassis.sh" "$root"
cmp fit.tsv "$here/fit.tsv"
(cd balanced; shasum -a 256 --quiet -c saved.sha256)
identity
echo 'Lateral STEP displacements, diagonal failure control, U141 budget and R43 overlay reproduced.'
