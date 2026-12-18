#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
sh "$here/run.sh" "${1:?original root}"
echo 'U332 verified same-frame Start, aligned reads and the sub-tick lift counterexample.'
