#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
sh "$here/run.sh" "${1:?original root}"
echo 'U362 verified the post-Hall controls, five fault cases and the 70 us expiry boundary.'
