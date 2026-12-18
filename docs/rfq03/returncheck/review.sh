#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")/.."
sh risecheck/review.sh
for group in wholeframe fitpose watchtrace returncheck; do
    sh "$group/check.sh"
done
echo 'U653-U668 offline replays passed. No board, power or manufacturing release.'
