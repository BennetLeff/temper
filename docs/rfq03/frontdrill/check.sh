#!/bin/sh
# Run after U280. Validate each parent and keep all generated work disposable.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent="$PWD/rimrear"
root=$(cd "$1" && pwd)
test -f "$parent/.scratch"
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$parent";shasum -a256 --quiet -c "$here/parent.sha256" "$here/readers.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
rustc --edition 2021 -O -Dwarnings "$here/select.rs" -o select
./select "$parent" >candidates
cmp candidates "$here/moves.tsv"
sh "$here/filter.sh" | cmp - "$here/retained.tsv"
mkdir moves retained joint
for p in moves retained;do
    (cd "$p";sh "$here/case.sh" "$parent" "$root" "$p")
done
(cd joint;sh "$here/../assembled/check.sh" "$work/retained" "$root")
sh "$here/../viascan/check.sh" "$parent" "$work/retained"
