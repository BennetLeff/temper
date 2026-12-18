#!/bin/sh
# Rebuild with the U266 reroute in place. Keep the U251 pilot as a control.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent="$PWD/rimreserve"
root=$(cd "$1" && pwd)
test -f "$parent/.scratch"
(cd "$here";shasum -a256 --quiet -c results.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
for profile in uniform equal;do
    (
        mkdir "$profile";cd "$profile"
        sh "$here/run.sh" "$parent" "$root" "$profile"
        sh "$here/export.sh" "$parent"
        cd plots
        shasum -a256 --quiet -c "$here/$profile.sha256"
        sh "$here/inspect.sh" "$profile"
    )
done
echo 'U275 verified two shaped grids on U266, all nine areas and every unchanged plot.'
