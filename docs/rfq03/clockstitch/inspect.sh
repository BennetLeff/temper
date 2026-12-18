#!/bin/sh
# Run in an added-via trial. Arguments are U336, U337, U312 geometry parent, root.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export LC_ALL=C KICAD_CONFIG_HOME="$PWD/inspection"
sh "$here/supply.sh" "$2"
# The parent supplies the unchanged U312 layer readers and reversal controls.
sed 's/("control", "balanced")/("balanced",)/' adapters/offset.py >extract.py
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
LC_ALL=en_US.UTF-8 "$kpy" -IB extract.py "$4/worktrees/ctrl-c51/zapote/controller" 2>geometry.log
cmp analog.txt "$3/analog.txt"
cp -R "$3/revised" "$3/refined" .
for f in all fourth;do
    sed 's/assert_eq!(via_count, 1328)/assert_eq!(via_count, if folder=="balanced" {1335} else {1328})/' "$3/$f.rs" >"$f.rs"
    rustc --edition 2021 -Dwarnings -O "$f.rs" -o "$f"
    "./$f" >"$f.tsv"
done
cmp all.tsv fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
mkdir post
sed -n '/^cat >planes.py/,/^PY$/p' "$here/../frontdrill/inspect.sh" >planes.sh
sh planes.sh
LC_ALL=en_US.UTF-8 "$kpy" -IB planes.py >post/planes.tsv 2>planes.log || { tail -6 planes.log;exit 1; }
cmp post/planes.tsv "$1/post/planes.tsv"
cp "$1/samples.tsv" .
sh "$here/../rimland/margin.sh"
cmp extended.tsv "$1/extended.tsv"
sh "$here/read.sh" "$PWD"
cp balanced/geometry.tsv .
rustc -O -Dwarnings --edition 2021 "$here/find.rs" -o rank_sites
./rank_sites >after.tsv
