#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/replay" "$work/risecheck"
cp ../risecheck/timing.cjs "$work/risecheck/"
cp ../returncheck/trace.cjs ../returncheck/steps.cjs window.cjs "$work/replay/"
for overlay in bounds.patch gated.patch; do
    patch -s -F0 -d "$work/replay" -p1 <"$overlay"
done
node proof.cjs
node "$work/replay/steps.cjs"
node "$work/replay/trace.cjs" parallel
