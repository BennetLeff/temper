#!/usr/bin/env bash
# Four-layer copper spacing screen (unified/spacing.rs, unchanged) on one project directory.
# argv: project-directory output-file
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
rfq=$here/../..
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
out=$(cd "$(dirname "$2")" && pwd -P)/$(basename "$2")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cp "$1"/section.kicad_{pcb,pro,dru} "$t/"
python3 -IB "$here/domains.py" "$t/section.kicad_dru" "$t/domains"
rustc --edition 2021 -O "$rfq/unified/spacing.rs" -o "$t/spacing"
cd "$t"
"$K" -IB "$rfq/recovery/copper.py" --all-copper >polys 2>kicad.log
./spacing >"$out"
