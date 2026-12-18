#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
sh "$here/run.sh" "${1:?original root}"
echo 'U343 verified two unchanged transport replays and the 100 us Start expiry boundary.'
