#!/usr/bin/env bash
# The full U876 job is the immutable input. Exclude withdrawn assembly data.
set -euo pipefail
export LC_ALL=C TZ=UTC COPYFILE_DISABLE=1
here=$(cd "$(dirname "$0")" && pwd -P)
test "$#" = 1 && test ! -e "$1"
dest=$(cd "$(dirname "$1")" && pwd -P)/$(basename "$1")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
unzip -q "$here/../benchfull/Temper-Bench1-Full-HOLD.zip" -d parent
(cd parent;shasum -a 256 --quiet -c CONTENTS.sha256)
mkdir -p job/assembly
cp parent/{Bench1-Bare-HOLD.zip,Drills.csv,Inspection.csv,Fabrication.md,Electrical.md} job/
cp parent/assembly/{Other-processes.csv,Pad-map.csv,Extras.csv,Top-review.gtp,Harness.tsv,Rail-screen.tsv} job/assembly/
cp "$here"/assembly/{Full-BOM.csv,Full-CPL.csv,Full-inventory.csv,Placement-review.tsv,Manual.tsv,Fit.tsv,Review.svg,J1.tsv,Supply.tsv,Sourcing-8.csv,Screen.tsv,Loop.tsv} job/assembly/
cp "$here"/{HOLD.md,Engineering.md} job/
cmp job/assembly/Full-CPL.csv parent/assembly/Full-CPL.csv
cd job
find . -type f |cut -c3- |sort |while read -r f;do shasum -a 256 "$f";done > ../manifest
mv ../manifest CONTENTS.sha256
find . -type f -exec touch -t 202612210000.00 {} +
find . -type f |cut -c3- |sort |zip -q -X "$dest" -@
unzip -tq "$dest" >/dev/null
