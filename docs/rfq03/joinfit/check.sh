#!/bin/sh
# Run in joined/ with a completed U205 replay in ../rescue/.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
identity(){
    for study in . ../harness ../j3limit;do
        (cd "$here/$study"; shasum -a 256 --quiet -c results.sha256)
    done
    (cd ../rescue/balanced; shasum -a 256 --quiet -c saved.sha256)
    (cd balanced; shasum -a 256 --quiet -c saved.sha256)
    shasum -a 256 --quiet -c "$here/../joined/geometry.sha256"
    cmp ../rescue/fit.tsv "$here/../j3limit/fit.tsv"
    cmp ../rescue/overlay/cad/registered.json "$here/../coverage/registered.json"
}
identity
sh "$here/export.sh"
rustc --edition 2021 -Dwarnings "$here/sweep.rs" -o fit/sweep
fit/sweep >fit/cases.tsv
cmp fit/cases.tsv "$here/cases.tsv"
sh "$here/measure.sh" "$root"
cmp fit/clearance.tsv "$here/clearance.tsv"
cmp fit/registered.json "$here/../coverage/registered.json"
identity
echo 'Verified J12 body shift, 30 mm withdrawal and both historical R43 poses.'
