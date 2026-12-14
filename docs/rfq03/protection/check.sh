#!/bin/sh
# Pairing checks the baseline, the two archives and pin roles before simulation.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root with original worktrees}" && pwd)
sh "$here/../pairing/check.sh" "$root"
(cd "$root"; shasum -a 256 --quiet -c "$here/inputs.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
rustc --edition 2021 -Dwarnings "$here/edges.rs" -o edges
ngspice -n -b "$here/edges.cir" > spice.log
./edges > result
cmp "$here/results.txt" result
cat result
mv spice.log good
for key in ideal_t reduced_t first second logic_t contract_t; do
    sed "s/^${key} .*/${key} = 0.5/" good > spice.log
    if ./edges > defect 2>&1; then exit 1; fi
    grep -Fq "SPICE $key:" defect
done
echo 'Rejected six independently altered transient results.'
