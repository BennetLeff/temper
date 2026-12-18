#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp ../wholeframe/frames.c skew.h "$work/"
patch -s -F0 -p1 -d "$work" <../returncheck/parallel.patch
patch -s -F0 -p1 -d "$work" <gated.patch
cc -std=c11 -O3 -Wall -Wextra -Werror -UNDEBUG "$work/frames.c" -lm -o "$work/frames"
"$work/frames"
