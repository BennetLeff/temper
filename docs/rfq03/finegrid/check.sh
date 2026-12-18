#!/bin/sh
# Run from the controller scratch directory with U251 present.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent="$PWD/rimfront"
root=$(cd "${1:?original root}" && pwd)
test -f "$parent/.scratch"
(cd "$here";shasum -a256 --quiet -c results.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
sh "$here/run.sh" "$parent" "$root"
shasum -a256 --quiet -c "$here/outputs.sha256"
cmp plots/plots.tsv "$here/plots.tsv"
(cd plots;sh "$here/contacts.sh") >contacts.tsv
cmp contacts.tsv "$here/contacts.tsv"
(cd plots;sh "$here/../windowmargin/check.sh" oblong.art)
(cd "$parent";sh "$here/range.sh") >sweep.tsv
cmp sweep.tsv "$here/clearance.tsv"
echo 'U262 matched the U4 grid, retained copper and 524 expanded rim samples.'
(cd plots;sh "$here/reject.sh")
