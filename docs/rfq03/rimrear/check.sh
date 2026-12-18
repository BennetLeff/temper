#!/bin/sh
# Check retained evidence from rimrear/ in disposable replay.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
for d in "$here" "$here/../finegrid" "$here/../rim" "$here/../rimreserve" "$here/../rimnext";do
    (cd "$d"; shasum -a256 --quiet -c results.sha256)
done
sh "$here/verify.sh"
cmp geometry.diff "$here/geometry.diff"
cmp samples.tsv "$here/samples.tsv"
cmp clearance.tsv "$here/clearance.tsv"
sh "$here/reject.sh"
