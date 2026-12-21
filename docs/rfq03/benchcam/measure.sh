#!/usr/bin/env bash
# Compare X2 conductor regions in the unzipped inner archive, then narrow
# only the private copy of the In1 flat by 100 um and check the measured delta.
set -euo pipefail
export LC_ALL=C
n=$(cd "$(dirname "$0")" && pwd -P)
cd "$1"
rustc --edition 2021 -O -Dwarnings "$n/sections.rs" -o sections
(cd readback/manufacturing && ../../sections) > sections.tsv
cmp "$n/sections.tsv" sections.tsv
mkdir narrower
cp readback/manufacturing/*.{g1,g2,gtl,gbl} narrower/
(
    cd narrower
    sed -i.bak 's/Y-34350500D01/Y-34450500D01/' section-In1_Cu.g1
    ../sections > test.tsv
    awk -F '\t' '$2=="In1 upper at X78" && $7=="0.546503" {n++} END {exit (n!=1)}' test.tsv
    if cmp -s test.tsv ../sections.tsv; then exit 1; fi
)
echo "14 Gerber sections match. A 100 um In1 narrowing changed the X78 result from 0.646503 to 0.546503 mm."
