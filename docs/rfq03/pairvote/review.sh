#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
prior=$(mktemp)
trap 'rm -f "$prior"' EXIT
sh ../dualveto/review.sh >"$prior" &
pid=$!
rc=0
sh check.sh || rc=1
wait "$pid" || rc=1
cat "$prior"
test "$rc" = 0
echo '16 offline groups passed. Keep J4 disconnected and manufacturing on hold.'
