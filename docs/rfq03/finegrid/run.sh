#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
export here
parent=$(cd "${1:?rimfront}" && pwd)
root=$(cd "${2:?original root}" && pwd)
test -f "$parent/.scratch"
(cd "$here";shasum -a256 --quiet -c inputs.sha256)
(cd "$parent";shasum -a256 --quiet -c "$here/parent.sha256")
mkdir oblong
# Use U243's exact source and library editor, selecting a dimension pair by
# position before reading each size record. Validate against the plotted set.
# shellcheck disable=SC2016
sed -e 's/^here=.*/:/' -e '/^        if .*size 0/i\
INSERT_GRID
' "$here/../windows/build.sh" | sed -e "/^INSERT_GRID/r $here/sizing.awk" -e '/^INSERT_GRID/d' >build.sh
grep -q 'key in widths' build.sh
(cd oblong; sh ../build.sh "$parent" "$root" oblong)
# Reuse the U248 copper comparison. Read both the parent and grid openings.
sed -e 's/"rim", "center", "narrow", "oblong"/"rim", "oblong"/' \
    -e 's/for name in rim center narrow oblong/for name in rim oblong/' \
    -e '/^python3 -IB source\/stencil\/readback.py$/q' "$here/../windows/export.sh" >export.sh
# shellcheck disable=SC2016
sed 's/^here=.*/:/' export.sh >plot.sh
sh plot.sh "$parent"
cd plots
sed 's/  joined[.]/  rim./' "$here/../joinart/inputs.sha256" | shasum -a256 --quiet -c -
# Reconstruct the U232 control in the existing record order within the U4 windows.
cp rim.nm center.nm
awk 'BEGIN {OFS="\t"} $1=="Paste" && $2=="F" && $3=="U4" && $5==50810000 && $6==900000 && $7==900000 {$4+=4394;n++} {print} END {if(n!=3)exit 1}' rim.art >center.art
grep '  center.art$' "$here/../windows/outputs.sha256" | shasum -a256 --quiet -c -
for variant in rim oblong;do
    awk -v v="$variant" '$1==v && $2!="F_Paste.gtp"{print $2,$3}' plots.tsv >"$variant.fixed"
done
cmp rim.fixed oblong.fixed
(cd ../oblong/balanced;shasum -a256 --quiet -c saved.sha256;shasum -a256 controller.kicad_pcb)
