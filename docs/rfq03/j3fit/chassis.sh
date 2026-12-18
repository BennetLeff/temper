#!/bin/sh
# Run the existing U127 overlay in a new scratch directory with this trial.
set -eu
test -f .scratch && test -f balanced/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
export previous="$here/../underside"
mkdir overlay
(
    cd overlay
    cp -R ../balanced ../../original ../.scratch .
    cp ../adapters/cad.sh .
    cp "$previous/fit.py" .
    patch -s -p1 -F0 -i "$here/../offset/chassis/fit.patch"
    patch -s -p1 -F0 -i "$here/../offset/chassis/cad.patch"
    sed -i.bak 's@final/[.]scratch@balanced/.scratch@' cad.sh
    # Relative to R8-VIA, J3 moves 0.040 mm at U124 and another 0.078 here.
    sed -i.bak 's/shift(s.r8\[ref\],0.040)/shift(s.r8[ref],0.118)/;s/85.96 if report/85.882 if report/' fit.py
    sh cad.sh "$1"
    cp cad/fit.tsv ../fit.tsv
)
