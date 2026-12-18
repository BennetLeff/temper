#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
node budget.cjs
node steps.cjs
node trace.cjs single
node separation.cjs
node trace.cjs parallel
cp ../wholeframe/frames.c "$work/frames.c"
patch -s -F0 -d "$work" -p1 <parallel.patch
cc -std=c11 -O3 -Wall -Wextra -Werror -UNDEBUG "$work/frames.c" -lm -o "$work/frames"
"$work/frames"
