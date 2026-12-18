#!/bin/sh
# Same two retained read-only trial directories as stitchpaths/check.sh.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
paths="$here/../stitchpaths"
a=$(cd "${1:?U336}" && pwd)
b=$(cd "${2:?U357}" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
(cd "$paths"; shasum -a256 --quiet -c results.sha256)
(cd "$a"; shasum -a256 --quiet -c "$here/../dualroute/route.sha256" "$paths/before.sha256")
(cd "$b"; shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256" "$paths/after.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
touch .scratch
for name in before after; do
    parent=$a
    if test "$name" = after; then parent=$b; fi
    sed -e '/^; DRILL file KiCad .* date /d' -e '/^; #@! TF.CreationDate,/d' "$parent/balanced/artwork/controller.drl" >"$name.drl"
done
shasum -a256 --quiet -c "$paths/drill.sha256"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$work/config" LC_ALL=en_US.UTF-8 "$kpy" -IB "$paths/read.py" "$a" "$b" 2>reader.log || { tail -12 reader.log; exit 1; }
cmp before.In1 after.In1
cmp before.In4 after.In4
rustc --edition 2021 -Dwarnings -O --test "$here/margin.rs" -o tests
./tests
rustc --edition 2021 -Dwarnings -O "$here/margin.rs" -o margin
./margin "$paths" "$b"
for report in margins routes angles summary; do
    cmp "$report.tsv" "$here/$report.tsv"
done
awk -F '\t' '
$1==200 && $2==50 && $3==24 && $4==275 && $8 {ok+=($13!="-"); n++}
$1==201 && $8 && $12=="anchor" {blocked++}
END {exit n!=20 || ok!=17 || blocked!=2}
' routes.tsv
awk -F '\t' '$1==200 {m++} END {exit m!=3}' angles.tsv
echo 'U384 verified 40 approaches at 200 um and located two anchor limits at 201 um.'
