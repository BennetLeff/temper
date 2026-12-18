#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
export here
parent=$(cd "$1" && pwd)
# The original flash reader remains authoritative for U251 and all drill identities.
# Compare copper on both copies before normalizing masks, paste and drill exports.
# shellcheck disable=SC2016
sed -e 's/^here=.*/:/' -e 's/"rim", "center", "narrow", "oblong"/"rim",/' \
    -e 's/for name in rim center narrow oblong/for name in rim oblong/' \
    -e '/^python3 -IB source\/stencil\/readback.py$/q' "$here/../windows/export.sh" >plot.sh
sh plot.sh "$parent"
cd plots
sed 's/  joined[.]/  rim./' "$here/../joinart/inputs.sha256" | shasum -a256 --quiet -c -
head -7 "$here/../finegrid/plots.tsv" | cmp - plots.tsv
for board in rim oblong;do
    for suffix in F_Mask.gts B_Mask.gbs F_Paste.gtp B_Paste.gbp PTH.drl NPTH.drl;do
        sed -e '/^%TF.CreationDate,/d' -e '/^G04 Created by KiCad/d' -e '/^; DRILL file KiCad .* date /d' -e '/^; #@! TF.CreationDate,/d' \
            "$board/art/controller-$suffix" >"$board.$suffix"
        if test "$suffix" != F_Paste.gtp;then cmp "rim.$suffix" "$board.$suffix";fi
    done
done
shasum -a256 oblong.F_Paste.gtp ../oblong/balanced/controller.kicad_pcb
