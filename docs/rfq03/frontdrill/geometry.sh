#!/bin/sh
set -eu
export LC_ALL=C KICAD_CONFIG_HOME="$PWD/preparation"
parent=$1
root=$2
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
sed 's/("control", "balanced")/("balanced",)/' adapters/offset.py >extract.py
LC_ALL=en_US.UTF-8 "$kpy" -IB extract.py "$root/worktrees/ctrl-c51/zapote/controller" 2>geometry.log
cmp analog.txt "$parent/analog.txt"
cp -R "$parent/revised" "$parent/refined" .
for f in all fourth;do
    rustc --edition 2021 -O -Dwarnings "$parent/$f.rs" -o "$f"
    "./$f" >"$f.tsv"
done
cmp all.tsv fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
