#!/bin/sh
# Inputs are U336, U337, the U312 readers and original root. Never change a parent.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$1";shasum -a256 --quiet -c "$here/inputs.sha256" "$here/../dualroute/route.sha256")
(cd "$2";shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256")
(cd "$3";shasum -a256 --quiet -c "$here/readers.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/prior" "$tmp/trial"
cd "$tmp/prior"
cp "$1/balanced/geometry.tsv" .
sh "$here/read.sh" "$1"
rustc -O -Dwarnings --edition 2021 "$here/find.rs" -o rank_sites
./rank_sites >before.tsv
cmp before.tsv "$here/before.tsv"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$PWD/config" LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/screen.py" "$2/oblong/balanced/controller.kicad_pcb" >choices 2>screen.log || { tail -8 screen.log;exit 1; }
shasum -a256 --quiet -c "$here/options.sha256"
for table in rejected neck rear sites; do
    grep -Fx -f "$here/$table.tsv" choices |cmp - "$here/$table.tsv"
done
echo 'U355 verified 24 clock vias on the plotted ground planes and 21263 candidate sites.'
cd "$tmp/trial"
sh "$here/build.sh" "$1" "$2" "$4"
sh "$here/inspect.sh" "$@"
sh "$here/art.sh" "$2"
rustc --edition 2021 -Dwarnings -O "$here/reserve.rs" -o reserve
./reserve "$2/plots/rim.art" >reserve.tsv
cmp reserve.tsv "$here/reserve.tsv"
cmp supply.tsv "$here/supply.tsv"
cmp after.tsv "$here/after.tsv"
shasum -a256 --quiet -c "$here/outputs.sha256"
sh "$here/../stitchpaths/check.sh" "$1" "$PWD"
sh "$here/../stitchmargin/check.sh" "$1" "$PWD"
sh "$here/../stitchedmask/check.sh" "$2" "$PWD"
sh "$here/../maskpriority/check.sh" "$2" "$PWD"
sh "$here/../stencilreserve/check.sh" "$2" "$PWD"
sh "$here/../j3gap/check.sh" "$4" "$PWD"
sh "$here/../u4print/check.sh" "$4" "$PWD"
sh "$here/../j4split/check.sh" "$4" "$PWD"
sh "$here/../j16regen/native.sh" "$4" "$PWD"
echo 'U358 verified seven extra ground vias, fourteen erosion comparisons and unchanged stencil geometry.'
