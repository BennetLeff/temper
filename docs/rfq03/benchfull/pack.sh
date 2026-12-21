#!/usr/bin/env bash
# Explicit allowlist. No legacy BOM, partial stencil, executable or other board.
set -euo pipefail
export LC_ALL=C TZ=UTC COPYFILE_DISABLE=1
here=$(cd "$(dirname "$0")" && pwd -P)
test "$#" = 1 && test ! -e "$1" || { echo 'Use a new output ZIP path' >&2; exit 2; }
dest=$(cd "$(dirname "$1")" && pwd -P)/$(basename "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir assembly
cp "$here"/{HOLD.md,Electrical.md,Bench1-Bare-HOLD.zip,Drills.csv,Inspection.csv} .
sed -e 's/20 December 2026/21 December 2026/' \
    -e 's/Quote the unchanged artwork first./Preserve the unit artwork. Include removable tooling rails and fiducials per HOLD.md./' \
    "$here/../benchcam/Fabrication.md" > Fabrication.md
cp "$here"/assembly/{Full-BOM.csv,Full-CPL.csv,Full-inventory.csv,Other-processes.csv,Extras.csv,Top-review.gtp,Harness.tsv,Pad-map.csv,Placement-review.tsv,Sourcing-11.csv,Supply.tsv,Rail-screen.tsv} assembly/
find . -type f ! -name CONTENTS.sha256 | cut -c3- | sort | while read -r file;do shasum -a 256 "$file";done > CONTENTS.sha256
find . -type f -exec touch -t 202612210000.00 {} +
find . -type f | cut -c3- | sort | zip -q -X "$dest" -@
unzip -tq "$dest" >/dev/null
