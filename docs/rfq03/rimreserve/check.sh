#!/bin/sh
# Check retained evidence from rimreserve/ in disposable replay.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
for d in "$here" "$here/../finegrid" "$here/../rim" "$here/../rimfront" "$here/../rimnext";do
    (cd "$d"; shasum -a256 --quiet -c results.sha256)
done
sh "$here/verify.sh"
cmp geometry.diff "$here/geometry.diff"
cmp samples.tsv "$here/samples.tsv"
sh "$here/control.sh"
cmp sensitivity.tsv "$here/sensitivity.tsv"
