#!/bin/sh
# U324 route, U325 stencil, U312 reference, original root. Use absolute paths.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/route" "$tmp/final"
(
    cd "$tmp/route"
    sh "$here/build.sh" "$1" "$4"
    sh "$here/../rimland/inspect.sh" "$3" "$4"
    sh "$here/../rimland/margin.sh"
    sh "$here/proof.sh" "$1"
    shasum -a256 --quiet -c "$here/route.sha256"
)
cd "$tmp/final"
sh "$here/joint.sh" "$tmp/route" "$4"
sh "$here/art.sh" "$2"
sh "$here/../placementdelta/check.sh" "$2" "$PWD" "$4"
sh "$here/../maskangle/check.sh" "$PWD"
sh "$here/../maskdatum/check.sh" "$PWD"
sh "$here/../maskerror/check.sh" "$PWD"
sh "$here/../backpolarity/check.sh" "$PWD" "$4"
sh "$here/../clockstitch/check.sh" "$tmp/route" "$PWD" "$3" "$4"
