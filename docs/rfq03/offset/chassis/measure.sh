#!/bin/sh
set -eu
test -f .scratch && test -f balanced/.scratch || exit 1
chassis=$(cd "$(dirname "$0")" && pwd)
cp adapters/cad.sh .
cp "${previous:?}/fit.py" .
patch -s -p1 -F0 -i "$chassis/fit.patch"
patch -s -p1 -F0 -i "$chassis/cad.patch"
sh cad.sh "$1"
cmp cad/fit.tsv "$chassis/fit.tsv"
echo 'Reproduced both mounting positions and J3 withdrawal geometry. Physical fit remains open.'
