#!/usr/bin/env bash
set -euo pipefail
h=$(cd "$(dirname "$0")" && pwd -P)
test ! -e "${1:?new study directory}"
cp -R base "$1"
cd "$1"
cp -R ../recomp/source/{elec,new.tsv} .
mkdir build
cp ../recomp/source/build/default.net build/
io(){
    "$K" -IB "$@" 2>>io.log || { tail -8 io.log >&2;exit 1; }
}
io "$h/board.py" place
../rules
io prepare.py export >before
awk 'NR==FNR {sites[$1]=1;next} $1=="P" {split($3,p,"."); if(p[1] in sites && $2!="-") $9=1} {print}' "$h/moves.tsv" before >geo
../route
io prepare.py route
io "$h"/../recovery/refill.py >fill.log
cat fill.log
io "$h"/../recovery/read.py >dump
io prepare.py export >placed
io "$h"/../recovery/copper.py --all-copper >polys
../spacing |tee geometry.txt
../neck dump
