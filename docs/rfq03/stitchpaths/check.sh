#!/bin/sh
# Both parent directories must be retained until the replay finishes.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
a=$(cd "${1:?U336}" && pwd)
b=$(cd "${2:?U357}" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$a";shasum -a256 --quiet -c "$here/../dualroute/route.sha256" "$here/before.sha256")
(cd "$b";shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256" "$here/after.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
touch .scratch
cp "$here/../clockstitch/before.tsv" "$here/../clockstitch/after.tsv" .
for name in before after;do
    parent=$a
    if test "$name" = after;then parent=$b;fi
    cmp "$parent/balanced/artwork/all-strokes.txt" "$parent/balanced/artwork/in4-strokes.txt"
    sed -e '/^; DRILL file KiCad .* date /d' -e '/^; #@! TF.CreationDate,/d' "$parent/balanced/artwork/controller.drl" >"$name.drl"
done
shasum -a256 --quiet -c "$here/drill.sha256"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$work/config" LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/read.py" "$a" "$b" 2>reader.log || { tail -12 reader.log;exit 1; }
cmp before.In1 after.In1
cmp before.In4 after.In4
rustc --edition 2021 -Dwarnings -O --test "$here/paths.rs" -o tests
./tests
rustc --edition 2021 -Dwarnings -O "$here/paths.rs" -o paths
./paths "$a" "$b"
for name in before after;do
    cmp "$name.paths" "$here/$name-paths.tsv"
    cmp "$name.vertices" "$here/$name-vertices.tsv"
done
cmp alternatives.tsv "$here/alternatives.tsv"
paste before.paths after.paths |awk 'NR>1 {
    if ($1!=$14 || $2!=$15 || $3!=$16 || $4!=$17 || $7!=$20 || $12+0<=0 || $25+0<=0) bad=1
    if ($7=="radial") {radial++; r1+=($11>=150); r2+=($24>=150)}
    else {approach++; a1+=($11>=150); a2+=($24>=150); shorter+=($25<$12); same+=($25==$12)}
} END {exit bad || NR!=81 || radial!=40 || approach!=40 || r1!=32 || r2!=40 || a1!=14 || a2!=17 || shorter!=16 || same!=24}'
echo 'U372 verified 40 clock approaches, 16 shorter witnesses and both reference planes.'
