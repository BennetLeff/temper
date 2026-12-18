#!/bin/sh
# Run after the standalone J3 placement and the combined electrical edit.
set -eu
export LC_ALL=C
test -f .scratch && test -f combined/balanced/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
root=$1
sh "$here/../rtd/read.sh" "$root" combined
cd combined
(
    cd post
    cp ../balanced/lands.tsv .
    head -41 "$here/../underside/projection.tsv" >projection.tsv
    cat ../balanced/projection.tsv >>projection.tsv
    rustc --edition 2021 -Dwarnings ../adapters/verify.rs -o verify
    ./verify . >solder.tsv
    cmp solder.tsv "$here/../j3fit/solder.tsv"
)
sh "$here/../rtd/stencil.sh" combined
sh "$here/../j3fit/cad.sh" "$root"
cmp bodies.tsv "$here/../j3fit/bodies.tsv"
cmp budget.tsv "$here/../j3fit/budget.tsv"
sh "$here/../j3fit/chassis.sh" "$root"
cmp fit.tsv "$here/../j3fit/fit.tsv"
echo 'Combined return projection, mask, paste and R43 overlay reproduced.'
