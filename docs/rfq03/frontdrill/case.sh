#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
root=$2
profile=$3
sh "$here/build.sh" "$parent" "$root" "$profile"
sh "$here/geometry.sh" "$parent" "$root"
sh "$here/inspect.sh" "$parent" "$root" "$profile"
sh "$here/delta.sh" "$parent"
shasum -a256 --quiet -c "$here/$profile.sha256"
case "$profile" in
    moves)
        sh "$here/../viaexposure/check.sh" "$parent/balanced/geometry.tsv" "$PWD/balanced/geometry.tsv";;
    retained)
        sh "$here/risk.sh" "$parent"
        cmp retained-pairs.tsv "$here/retained-pairs.tsv"
        echo 'U294 verified 13 retained moves against the native board, both plots and drill records.';;
    *) exit 1;;
esac
