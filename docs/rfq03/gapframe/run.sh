#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp ../wholeframe/frames.c ../gatedframe/skew.h gap.h "$work/"
for overlay in ../returncheck/parallel.patch ../gatedframe/gated.patch insert.patch; do
    patch -s -F0 -p1 -d "$work" <"$overlay"
done
cc -std=c11 -O3 -Wall -Wextra -Werror -UNDEBUG "$work/frames.c" -lm -o "$work/frames"
"$work/frames"
