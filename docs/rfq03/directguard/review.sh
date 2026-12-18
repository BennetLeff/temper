#!/bin/sh
# Run the two independent batches concurrently, then emit in a stable order.
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sh ../pairvote/review.sh >"$tmp/prior" &
pid=$!
rc=0
for group in clockbounds grantrace levelwindow pulsemerge directguard; do
    sh "../$group/check.sh" >"$tmp/$group" || rc=1
done
wait "$pid" || rc=1
cat "$tmp/prior" "$tmp/clockbounds" "$tmp/grantrace" "$tmp/levelwindow" "$tmp/pulsemerge" "$tmp/directguard"
test "$rc" = 0
echo '21 offline groups passed. Keep J4 disconnected. No power or manufacturing release.'
