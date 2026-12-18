#!/bin/sh
# Execute inside the angular scratch directory after angular/run.sh.
set -eu
export LC_ALL=C
test -f .scratch && test -f balanced/.scratch && test -f ../backvias/trial.step || exit 1
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
identity(){
    for study in . ../rotation ../j3fit ../offset/chassis;do
        (cd "$here/$study"; shasum -a 256 --quiet -c results.sha256)
    done
    (cd balanced; shasum -a 256 --quiet -c saved.sha256)
    (cd ../backvias/balanced; shasum -a 256 --quiet -c saved.sha256)
    shasum -a 256 --quiet -c "$here/../angular/geometry.sha256"
    shasum -a 256 --quiet -c "$here/adapters.sha256"
}
identity
# The U143 replay re-exports the control and the routed trial and checks
# the R43 registration. J3 now sits another 0.005 mm along board Y.
export j3fit="$here/../j3fit"
# shellcheck disable=SC2016
sed -e 's@^here=.*@here=$j3fit@' -e 's/0[.]118/0.123/g;s/85[.]882/85.877/g' \
    "$j3fit/chassis.sh" >chassis.sh
sh chassis.sh "$root"
cmp fit.tsv "$here/fit.tsv"
sh "$here/measure.sh" "$root"
for file in pivots.tsv witnesses.tsv coverage.tsv budget.tsv;do
    cmp "poses/trial/$file" "$here/$file"
done
identity
echo 'Verified 44 independent rotation bounds, U168 and trial witnesses, and historical R43 overlay.'
