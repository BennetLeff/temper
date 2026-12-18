#!/bin/sh
# $1 = U320 routed, $2 = U321 joint, $3 = U312 geometry reference.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$1";shasum -a256 --quiet -c "$here/../masktrial/route.sha256")
(cd "$2";shasum -a256 --quiet -c "$here/../masktrial/outputs.sha256")
work=$PWD
mkdir reject revised final
(cd reject;sh "$here/reject.sh" "$1" "$4")
(
    cd revised
    sh "$here/build.sh" "$1" "$4"
    sh "$here/inspect.sh" "$3" "$4"
    sh "$here/margin.sh"
    sh "$here/proof.sh" "$1"
)
cd final
sh "$here/joint.sh" "$work/revised" "$4"
sh "$here/art.sh" "$2"
sh "$here/../registerdisk/check.sh" "$PWD/plots" u325
sh "$here/../rimheadroom/check.sh" "$work/revised"
sh "$here/../maskreserve/check.sh" "$work/revised" "$work/final"
sh "$here/../dualroute/check.sh" "$work/revised" "$work/final" "$3" "$4"
