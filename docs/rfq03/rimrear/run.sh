#!/bin/sh
# Reuse the U217 DRC, layout, DFM, copper, drill and projection harness.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent="$here/../joined"
root=${1:?original root}
test -f .scratch && test -f joined/post/planes.tsv || exit 1
identity(){
    for d in "$here" "$here/../rimreserve" "$here/../rim" "$parent" "$here/../maskfit" "$here/../relief" "$here/../angular";do
        (cd "$d";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$root/worktrees/ctrl-c51/zapote/controller"; shasum -a256 --quiet -c "$here/../maskfit/owner.sha256")
    (cd rimreserve;shasum -a256 --quiet -c "$here/../rimreserve/boards.sha256")
    (cd rimreserve/balanced;shasum -a256 --quiet -c saved.sha256)
    (cd joined;shasum -a256 --quiet -c "$parent/geometry.sha256")
    (cd joined/balanced;shasum -a256 --quiet -c saved.sha256)
}
identity
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^identity$/d' \
    -e '/^mkdir joined/,$s/joined/rimrear/g' \
    -e 's@../../maskfit/balanced/@../../rimreserve/balanced/@g' \
    -e 's@run "$relief/edit.py"@run "$here/edit.py"@' \
    -e 's@sh "$here/adapt.sh"@sh "$parent/adapt.sh"@' \
    -e 's@here/adapters.sha256@parent/adapters.sha256@' \
    -e 's@^sh rimrear.sh@sh joined.sh@' \
    -e 's@^sh joined.sh@sh "$here/read.sh"; sh inspect-front.sh@' \
    -e '/^\.\/rim >/,$d' "$parent/run.sh" >rimrear-trial.sh
sed 's/else 25)/else 29)/' register/adapters/rtd.py >rear29.py
sed 's@run ../adapters/rtd.py final@run ../../rear29.py final@' rimrear-trial.sh >rimrear-run.sh
study="$here" parent="$parent" sh rimrear-run.sh "$root"
(cd rimrear;sh "$here/check.sh")
identity
echo "U280 verified rear rim return and exact drill identities."
