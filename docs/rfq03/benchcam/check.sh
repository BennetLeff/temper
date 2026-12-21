#!/usr/bin/env bash
set -euo pipefail
n=$(cd "$(dirname "$0")" && pwd -P)
if test "$#" = 1;then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    set -- "$1" "$tmp/out"
fi
test "$#" = 2
(cd "$n";shasum -a 256 --quiet -c package.sha256)
bash "$n/build.sh" "$@"
cmp "$n/Temper-Bench1-Order-Review.zip" "$2/Temper-Bench1-Order-Review.zip"
cmp "$n/Connectors.svg" "$2/readback/assembly/Connectors.svg"
bash "$n/measure.sh" "$2"
echo "Bench 1 $1 reproduced the complete review ZIP. Procurement remains on hold."
