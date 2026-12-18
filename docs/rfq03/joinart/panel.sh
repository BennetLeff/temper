#!/bin/sh
set -eu
: "${work:?}" "${reg:?}"
review=$(cd "$reg/.." && pwd)
export review
src="$review/webs"
(cd "$src"; shasum -a256 --quiet -c results.sha256)
cp "$reg/poses.sha256" "$work/"
# Ten changed poses relative to the R8 unit. Only these two top headers
# translate. Keep every aperture, drill, and the rear footprint transforms.
sed -e 's/"rear"/"joined"/g' \
    -e 's/let dy = if name !=/let dy = if name == "joined" { 0.136 } else if name !=/' \
    -e '/^        if id == "J3" {/c\
        if id == "J12" {\
            assert!(name=="joined" \&\& !reverse \&\& (x-u-0.1).abs()<1e-8 \&\& v==y \&\& a==c);\
            f.x += u-x;\
        } else if id == "J3" {
' -e '/^    assert_eq!($/{N;s/    assert_eq!(\n        changes,/    if name=="joined" { assert!(changes.remove("J12")); }\n    assert_eq!(\n        changes,/;P;D;}' \
    "$src/intervals.rs" >"$work/intervals.rs"
grep -q 'changes.remove("J12")' "$work/intervals.rs"
sed 's/"rear"/"joined"/' "$src/poses.py" >"$work/poses.py"
for table in counts sites;do
    sed 's/^rear/joined/' "$src/$table.tsv" >"$work/$table.tsv"
done
# shellcheck disable=SC2016
sed -e '/^(cd "$webs";/d' -e 's@\$webs/\.\./@$review/@g' \
    -e 's/rear/joined/g' -e 's@review/joined/plots@review/joinart/plots@' \
    -e 's/Reproduced 736/Joined trial reproduced 736/' "$src/check.sh" >"$work/panel-check.sh"
sed -e "/^cmp .*counts.tsv/r $review/regart/compare.sh" -e '/^cmp .*counts.tsv/d' \
    -e '/^cmp .*sites.tsv/d' "$src/build.sh" >"$work/build.sh"
grep -Fq 'for table in counts sites;do' "$work/build.sh"
sh "$work/panel-check.sh" "$@"
