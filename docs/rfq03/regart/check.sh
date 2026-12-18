#!/bin/sh
# Use the same independent readback and interval checks as U185–U187.
set -eu
export LC_ALL=C
reg=$(cd "$(dirname "$0")" && pwd)
export reg
base="$reg/../angleart"
(cd "$base";shasum -a256 --quiet -c results.sha256)
(cd "$reg";shasum -a256 --quiet -c results.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# Keep the earlier four-board comparisons intact. Run the fourth case again
# using new plots and measured component poses in a disposable directory.
# shellcheck disable=SC2016
sed -e 's/angular/register/g' -e 's@^here=.*@here="$reg"@' \
    -e '/^tmp=/d' -e '/^trap /d' -e '/^for f in inspection/,$d' \
    -e '/^cd mask$/a\
cp "$reg/../angleart/inspection.tsv" previous.tsv
' \
    -e 's@cat "$here/twist.rs"@cat "$work/limits.rs" "$here/residual.rs"@' \
    -e 's/twist(\&holes, \&openings);/twist(\&holes, \&openings); residual(\&holes, \&openings);/' \
    "$base/check.sh" >"$work/plots.sh"
sed -e 's/75, 76, 77, 100, 125/75, 76, 77, 90, 95, 100, 101, 105, 107, 108, 109, 110, 115, 120, 125/' "$base/twist.rs" >"$work/limits.rs"
mkdir "$work/rebuild"
export work
tmp="$work/rebuild" sh "$work/plots.sh" "$@"
cd "$work/rebuild/mask"
for f in inspection first twist radial shifts limits rightward;do
    cmp "$f.tsv" "$reg/$f.tsv"
done
sed 's/^rear/register/' "$reg/../rear/crosscheck.tsv" | cmp - crosscheck.tsv
# All ten radii include all 16 rear paste openings and all 1,328 vias.
awk -F '\t' '$2=="B" && $3=="Paste" { n++; if ($5!=0 || $7!=0) exit 1 }
    END{if(n!=10)exit 1}' radial.tsv
# Check continuous lower bounds and contacts on the correct signed side.
awk -F '\t' '
    $1=="Paste" && $2==107 && $3>0 {p++}
    $1=="Paste" && $2==108 && $4<0 && $5>0 && $6=="C44.2" {w++}
    $1=="Mask" && $2==100 && $3>0 {p++}
    $1=="Mask" && $2==101 && $4<0 && $5<0 && $6=="J12.2" {w++}
    $1=="FrontOtherNet" && $2==245 && $3>0 {p++}
    $1=="FrontOtherNet" && $2==246 && $4<0 && $6=="C39.2" {w++}
    $1=="RearOtherNet" && $2==381 && $3>0 {p++}
    $1=="RearOtherNet" && $2==382 && $4<0 && $6=="D3.1" {w++}
    END{if(p!=4 || w!=4) exit 1}' twist.tsv
# shellcheck disable=SC2016
sed -e 's/angular/register/g' -e 's/angleart/regart/g' -e 's@^art=.*@art="$reg"@' \
    -e '/^sh "$work\/check.sh"/d' "$base/panel.sh" >"$work/panel.sh"
cat >>"$work/panel.sh" <<'PANEL'
awk '{print} /witness\(&candidate, &trial, job,/ {print "        if job == \"register\" { isolate(&candidate, &mut trial); }"}' "$work/intervals.rs" >"$work/test.rs"
cat "$reg/isolate.rs" >>"$work/test.rs"
mv "$work/test.rs" "$work/intervals.rs"
sed -e "/^cmp .*counts.tsv/r $reg/compare.sh" -e '/^cmp .*counts.tsv/d' \
    -e '/^cmp .*sites.tsv/d' "$src/build.sh" >"$work/build.sh"
grep -Fq 'for table in counts sites;do' "$work/build.sh"
sh "$work/check.sh" "$@"
PANEL
sh "$work/panel.sh" "${3:?original root}" "${4:?stencil replay}" "$2" "$work/rebuild"
echo 'U199 verified rear paste through 150 um radial displacement and paired registration limits.'
