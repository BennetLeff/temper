#!/bin/sh
# Compare immutable controls and both timing changes in disposable copies.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
awk '/^control$/{on=1;next} /AfterRelease/{print;exit} on' "$here/results.tsv" |cmp - "$here/../startconfirm/results.tsv"
sh "$here/run.sh" "${1:?original root}"
echo 'U366 verified both GPIO orders, six fault vetoes and the 60 us expiry boundary.'
