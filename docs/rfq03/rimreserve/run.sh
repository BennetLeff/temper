#!/bin/sh
# Reuse the U217 DRC, layout, DFM, copper, drill and projection harness.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent="$here/../joined"
root=${1:?original root}
test -f .scratch && test -f joined/post/planes.tsv || exit 1
identity(){
    for d in "$here" "$here/../rimfront" "$here/../rim" "$parent" "$here/../maskfit" "$here/../relief" "$here/../angular";do
        (cd "$d";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$root/worktrees/ctrl-c51/zapote/controller"; shasum -a256 --quiet -c "$here/../maskfit/owner.sha256")
    (cd rimfront;shasum -a256 --quiet -c "$here/../rimfront/boards.sha256")
    (cd rimfront/balanced;shasum -a256 --quiet -c saved.sha256)
    (cd joined;shasum -a256 --quiet -c "$parent/geometry.sha256")
    (cd joined/balanced;shasum -a256 --quiet -c saved.sha256)
}
identity
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^identity$/d' \
    -e '/^mkdir joined/,$s/joined/rimreserve/g' \
    -e 's@../../maskfit/balanced/@../../rimfront/balanced/@g' \
    -e 's@run "$relief/edit.py"@run "$here/edit.py"@' \
    -e 's@sh "$here/adapt.sh"@sh "$parent/adapt.sh"@' \
    -e 's@here/adapters.sha256@parent/adapters.sha256@' \
    -e 's@^sh rimreserve.sh@sh joined.sh@' \
    -e 's@^sh joined.sh@sh "$here/read.sh"; sh inspect-front.sh@' \
    -e '/^\.\/rim >/,$d' "$parent/run.sh" >rimreserve-trial.sh
sed 's/else 25)/else 29)/' register/adapters/rtd.py >reserve29.py
sed 's@run ../adapters/rtd.py final@run ../../reserve29.py final@' rimreserve-trial.sh >rimreserve-run.sh
study="$here" parent="$parent" sh rimreserve-run.sh "$root"
(cd rimreserve;sh "$here/check.sh")
identity
echo "U266 verified rim reserve and exact drill identities."
