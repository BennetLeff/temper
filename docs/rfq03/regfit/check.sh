#!/bin/sh
# Run inside the register scratch directory after register/run.sh.
set -eu
export LC_ALL=C
test -f .scratch && test -f balanced/.scratch && test -f ../angular/fit.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../anglefit"
root=${1:?original Temper root}
identity(){
    for study in . ../anglefit ../rotation ../j3fit ../offset/chassis;do
        (cd "$here/$study"; shasum -a 256 --quiet -c results.sha256)
    done
    for study in balanced ../angular/balanced ../backvias/balanced;do
        (cd "$study"; shasum -a 256 --quiet -c saved.sha256)
    done
    shasum -a 256 --quiet -c "$here/../register/geometry.sha256"
    shasum -a 256 --quiet -c "$base/adapters.sha256"
    cmp ../angular/fit.tsv "$base/fit.tsv"
    cmp ../angular/poses/trial/pivots.tsv "$base/pivots.tsv"
}
identity
# J3 is unchanged. Reuse the pinned U181 export and both overlay poses.
sed -n '/^export j3fit=/,/^sh chassis.sh /p' "$base/check.sh" >overlay.sh
# shellcheck disable=SC2016
grep -Fqx 'sh chassis.sh "$root"' overlay.sh
# shellcheck disable=SC1091
. ./overlay.sh
cmp fit.tsv "$here/fit.tsv"
sh "$base/measure.sh" "$root"
for file in pivots.tsv coverage.tsv budget.tsv;do
    cmp "poses/trial/$file" "$here/$file"
done
cmp poses/trial/witnesses.tsv "$base/witnesses.tsv"
sh "$here/alternate.sh" "$root"
cmp right/limit.tsv "$here/limit.tsv"
cmp right/right.tsv "$here/right.tsv"
identity
echo 'Verified U193 STEP placement, 44 angular bounds, alternate C42 poses and historical R43 overlay.'
