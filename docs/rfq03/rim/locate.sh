#!/bin/sh
# Optional inspection in rim/. Use the existing KiCad projection, retaining
# bounds of each nominal miss and sweeping the same-net exclusion only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch || exit 1
(cd "$here"; shasum -a256 --quiet -c results.sha256 diagnostics.sha256)
shasum -a256 --quiet -c "$here/readers.sha256"
shasum -a256 --quiet -c "$here/geometry.sha256"
(cd balanced;shasum -a256 --quiet -c saved.sha256)
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_CONFIG_HOME="$PWD/preparation"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ln -s "$PWD/balanced" "$tmp/"
ln -s "$PWD/adapters" "$tmp/parent"
cd "$tmp"
mkdir adapters
touch .scratch
sed -e 's/for case in .*/for case in ("balanced",):/' -e '/^    zones/,$d' "$here/projection.py" >probe.py
printf 'exclude_nm\tlayer\tordinal\tleft_nm\ttop_nm\tright_nm\tbottom_nm\n' >locations.tsv
printf 'exclude_nm\tlayer\tnominal_count\tnominal_mm2\tcount130\tmm2_130\n' >sensitivity.tsv
for radius in 200000 201000 215000;do
    for f in project clock;do
        sed -e "s/200000, True/$radius, True/" -e '/        actual.BooleanSubtract(plane)/a\
        if grow == 0:\
            for i in range(actual.OutlineCount()):\
                box = actual.Subset(i, i+1).BBox()\
                print(b.GetLayerName(layer), grow, i, box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom())
' "parent/$f.py" >"adapters/$f.py"
    done
    LC_ALL=en_US.UTF-8 "$kpy" -IB probe.py >measured 2>probe.log || { tail probe.log;exit 1; }
    awk -v r="$radius" 'BEGIN{OFS="\t"} NF==7 && $2==0 {print r,$1,$3,$4,$5,$6,$7}' measured >>locations.tsv
    awk -v r="$radius" 'BEGIN{OFS="\t"} $1=="balanced"{print r,$2,$5,$6,$9,$10}' measured >>sensitivity.tsv
    if test "$radius" = 200000;then
        grep '^balanced' measured >actual
        grep '^balanced' "$here/rim-planes.tsv" | cmp - actual
    fi
done
for file in locations.tsv sensitivity.tsv;do
    cmp "$file" "$here/$file"
done
echo 'Verified nominal rim gap locations and two terminal sensitivity controls.'
