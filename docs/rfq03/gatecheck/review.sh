#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")/.."
sh returncheck/review.sh
for group in gatedframe gatecheck fitjoint; do
    sh "$group/check.sh"
done
echo 'U634-U675 offline replays passed. No board, power or manufacturing release.'
