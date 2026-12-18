#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
sh ../gatecheck/review.sh
sh check.sh
echo 'U634-U676 offline replays passed. No board, power or manufacturing release.'
