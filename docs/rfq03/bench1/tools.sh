#!/usr/bin/env bash
# Derive this revision's checkers in scratch. Keep the earlier studies runnable.
set -euo pipefail
h=$(cd "$(dirname "$0")" && pwd -P)
u=$h/../unified
mkdir -p code/{bench1,j4fowner}
cp "$h/../j4fowner/net.rs" code/j4fowner/
cp "$u"/{layout,verify}.rs "$h"/{ports,parts}.tsv code/bench1/
(cd code; patch -p1 -s -F0 -i "$h/tools.patch")
grep -v '^TP' Temper-PWM-Placement-Study/place.tsv > code/bench1/place.tsv
cat "$h/moves.tsv" >>code/bench1/place.tsv
sed 's/100, 150, 500/100, 150, 200, 250, 500/' "$h/../shutdown/delay.rs" >code/delay.rs
for f in code/bench1/{layout,verify} code/delay "$u"/{route,spacing} "$h"/{width,examine,rules,schedule,copper_view} "$h"/../recovery/{neck,copper} "$h"/../bayfit/{paths,return};do
    rustc --edition 2021 -Dwarnings -O "$f.rs" -o "${f##*/}"
done
