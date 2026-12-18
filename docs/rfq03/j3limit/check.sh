#!/bin/sh
# Run in rescue/ after the routed relief trial. U193 is a read-only sibling.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
test -f .scratch && test -f balanced/.scratch && test -f ../register/overlay/cad/reverse.step || exit 1
identity(){
    for study in . ../regfit ../anglefit ../rotation ../j3fit ../offset/chassis;do
        (cd "$here/$study"; shasum -a 256 --quiet -c results.sha256)
    done
    (cd balanced; shasum -a 256 --quiet -c saved.sha256)
    (cd ../register/balanced; shasum -a 256 --quiet -c saved.sha256)
    shasum -a 256 --quiet -c "$here/../relief/geometry.sha256"
    cmp ../register/fit.tsv "$here/../regfit/fit.tsv"
    cmp ../register/poses/trial/coverage.tsv "$here/../regfit/coverage.tsv"
}
identity
sh "$here/export.sh" "$root"
cmp fit.tsv "$here/fit.tsv"
sh "$here/measure.sh" "$root"
cmp limits/register/poses.tsv "$here/parent.tsv"
cmp limits/register/required.tsv "$here/required.tsv"
for file in budget.tsv coverage.tsv pivots.tsv poses.tsv;do
    cmp "limits/rescue/$file" "$here/$file"
done
identity
echo 'Verified J3 placement limits, 44 continuous bounds through 0.320 degrees and both R43 poses.'
