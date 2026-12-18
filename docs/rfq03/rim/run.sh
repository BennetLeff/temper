#!/bin/sh
# Reuse the U217 DRC, layout, DFM, copper, drill and projection harness.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent="$here/../joined"
root=${1:?original root}
test -f .scratch && test -f joined/post/planes.tsv || exit 1
identity(){
    for d in "$here" "$parent" "$here/../maskfit" "$here/../relief" "$here/../angular";do
        (cd "$d";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$root/worktrees/ctrl-c51/zapote/controller"; shasum -a256 --quiet -c "$here/../maskfit/owner.sha256")
    (cd joined;shasum -a256 --quiet -c "$parent/geometry.sha256")
    (cd joined/balanced;shasum -a256 --quiet -c saved.sha256)
}
identity
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^identity$/d' \
    -e '/^mkdir joined/,$s/joined/rim/g' \
    -e 's@../../maskfit/balanced/@../../joined/balanced/@g' \
    -e 's@run "$relief/edit.py"@run "$here/edit.py"@' \
    -e 's@sh "$here/adapt.sh"@sh "$parent/adapt.sh"@' \
    -e 's@here/adapters.sha256@parent/adapters.sha256@' \
    -e 's@^sh rim.sh@sh joined.sh@' \
    -e '/^\.\/rim >/,$d' "$parent/run.sh" >rim-trial.sh
study="$here" parent="$parent" sh rim-trial.sh "$root"
(cd rim;sh "$here/check.sh")
identity
echo 'U225 verified rim route separation, coverage comparisons and unchanged drill positions.'
