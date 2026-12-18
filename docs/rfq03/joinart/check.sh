#!/bin/sh
# Rebuild all six plots and identify every drill from a joined KiCad project.
set -eu
export LC_ALL=C
reg=$(cd "$(dirname "$0")" && pwd)
export reg
parent=$(cd "${2:?U161 directory}" && pwd)
root=$(cd "${3:?original root}" && pwd)
stencil=$(cd "${4:?stencil replay}" && pwd)
for study in . ../maskfit ../regart ../angleart;do
    (cd "$reg/$study";shasum -a256 --quiet -c results.sha256)
done
work=$(mktemp -d)
export work
trap 'rm -rf "$work"' EXIT
# Preserve the U208 decoding and IPC checks. Resolve the prior comparison
# from U193, and get closer angular brackets around the joined contacts.
# shellcheck disable=SC2016
sed -e 's/^reg=.*/:/' -e '/^work=/d' -e '/^trap /d' \
    -e '/^for dir /,/^done/d' -e '/^for f in inspection/,$d' \
    -e 's/maskfit/joined/g' -e 's@reg/geometry.sha256@reg/../joined/geometry.sha256@' \
    -e 's/110, 115/110, 111, 112, 113, 114, 115/' \
    -e '/^sed -e .*75, 76, 77/s@sed -e@sed -e "s/383, 400/383, 384, 385, 386, 387, 388, 389, 390, 400/" -e@' \
    "$reg/../maskfit/art.sh" >"$work/plot.sh"
sh "$work/plot.sh" "$1" "$parent"
cd "$work/rebuild/mask"
for f in inspection first twist radial shifts limits crosscheck;do
    cmp "$f.tsv" "$reg/$f.tsv"
done
cmp rightward.tsv "$reg/../regart/rightward.tsv"
awk '$2=="B" {n++; if ($5!=0 || $7!=0) exit 1}
    END{if(n!=20) exit 1}' radial.tsv
awk '
    ($1=="Mask" || $1=="Paste") && $2==110 && $3>0 {p++}
    ($1=="Mask" || $1=="Paste") && $2==111 && $4<0 && $5>0 && $6=="C44.2" {w++}
    $1=="FrontOtherNet" && $2==245 && $3>0 {p++}
    $1=="FrontOtherNet" && $2==246 && $4<0 && $6=="C39.2" {w++}
    $1=="RearOtherNet" && $2==384 && $3>0 {p++}
    $1=="RearOtherNet" && $2==385 && $4<0 && $6=="D3.1" {w++}
    END{if(p!=4 || w!=4) exit 1}' twist.tsv
sh "$reg/panel.sh" "$root" "$stencil" "$parent" "$work/rebuild"
echo 'U222 verified joined IPC, all rear openings, angular contacts and cut sites.'
