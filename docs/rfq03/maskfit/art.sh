#!/bin/sh
# Check U208 artwork. Reuse U199's independent reader without the panel case.
set -eu
export LC_ALL=C
reg=$(cd "$(dirname "$0")" && pwd)
export reg
base="$reg/../angleart"
for dir in "$base" "$reg/../regart" "$reg";do
    (cd "$dir"; shasum -a 256 --quiet -c results.sha256)
done
src=$(cd "${1:?maskfit scratch}" && pwd)
parent=$(cd "${2:?combined scratch}" && pwd)
(cd "$src/balanced"; shasum -a 256 --quiet -c saved.sha256)
(cd "$src"; shasum -a 256 --quiet -c "$reg/geometry.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export work
# shellcheck disable=SC2016
sed -e 's/angular/maskfit/g' -e 's@^here=.*@here="$reg"@' \
    -e '/^tmp=/d' -e '/^trap /d' -e '/^for f in inspection/,$d' \
    -e '/^cd mask$/a\
cp "$reg/../angleart/inspection.tsv" previous.tsv
' -e 's@cat "$here/twist.rs"@cat "$work/limits.rs" "$reg/../regart/residual.rs"@' \
    -e 's/twist(\&holes, \&openings);/twist(\&holes, \&openings); residual(\&holes, \&openings);/' \
    -e 's@"$here/../assembly/screen.rs"@"$work/input.rs"@' "$base/check.sh" >"$work/plots.sh"
sed '/a.id.starts_with("U34./s/a.id.starts_with/matches!(a.id, "J7.2" | "J12.2") || a.id.starts_with/' "$reg/../assembly/screen.rs" >"$work/input.rs"
sed -e 's/75, 76, 77, 100, 125/75, 76, 77, 90, 95, 100, 101, 105, 107, 108, 109, 110, 115, 120, 125/' "$base/twist.rs" >"$work/limits.rs"
mkdir "$work/rebuild"
tmp="$work/rebuild" sh "$work/plots.sh" "$src" "$parent"
cd "$work/rebuild/mask"
for f in inspection first twist radial shifts limits crosscheck;do
    cmp "$f.tsv" "$reg/$f.tsv"
done
cmp rightward.tsv "$reg/../regart/rightward.tsv"
awk '$2=="B" {n++; if ($5!=0 || $7!=0) exit 1}
    END{if(n!=20) exit 1}' radial.tsv
awk '
    ($1=="Mask" || $1=="Paste") && $2==107 && $3>0 {p++}
    ($1=="Mask" || $1=="Paste") && $2==108 && $4<0 && $5>0 && $6=="C44.2" {w++}
    $1=="FrontOtherNet" && $2==245 && $3>0 {p++}
    $1=="FrontOtherNet" && $2==246 && $4<0 && $6=="C39.2" {w++}
    $1=="RearOtherNet" && $2==381 && $3>0 {p++}
    $1=="RearOtherNet" && $2==382 && $4<0 && $6=="D3.1" {w++}
    END{if(p!=4 || w!=4) exit 1}' twist.tsv
awk '$4=="J7.2" || $4=="J12.2" {n++; if ($12<=0.15 || $11!="same") exit 1}
    END{if(n!=4) exit 1}' inspection.tsv
(cd "$src/balanced"; shasum -a 256 --quiet -c saved.sha256)
echo 'U208 verified maskfit plots, IPC drill identities and registration limits.'
