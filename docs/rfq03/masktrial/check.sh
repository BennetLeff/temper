#!/bin/sh
# Replay from U312 after the U306 selector and artwork checks have completed.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent="$PWD/rimfinish"
root=$(cd "${1:?original root}" && pwd)
identity(){
    for folder in masktrial maskmoves viafan viascan frontdrill assembled rimfinish rimland registerdisk;do
        (cd "$here/../$folder";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$parent";shasum -a256 --quiet -c "$here/rim.sha256" "$here/readers.sha256")
}
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir routed joint land
(
    cd routed
    sh "$here/apply.sh" "$parent" "$root"
    sh "$here/review.sh" "$parent" "$root"
    shasum -a256 --quiet -c "$here/route.sha256"
)
(
    cd joint
    sh "$here/joint.sh" "$work/routed" "$root"
    sh "$here/checkart.sh"
    sh "$here/../registerdisk/check.sh" "$PWD/plots" u321
)
(cd land;sh "$here/../rimland/check.sh" "$work/routed" "$work/joint" "$parent" "$root")
identity
