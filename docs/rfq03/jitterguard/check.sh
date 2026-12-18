#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
sh "$here/run.sh" "${1:?original root}"
echo 'U318 verified release cancellation and retained the seven-tick lift counterexample.'
