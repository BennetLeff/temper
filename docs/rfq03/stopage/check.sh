#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
sh "$here/setup.sh" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$here/../originals.sha256")
echo 'U390 verified 2790 post-Start schedules, three transport suites and unbound power. Host only.'
