#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
sh "$here/run.sh" "${1:?original root}"
echo 'U348 verified 190 early Starts, 950 Stops and the one-tick wake limits.'
