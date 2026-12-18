#!/bin/sh
# Check retained evidence from rimfinish/ in disposable replay.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
for d in "$here" "$here/../finegrid" "$here/../rim" "$here/../rimin2" "$here/../rimnext";do
    (cd "$d"; shasum -a256 --quiet -c results.sha256)
done
sh "$here/verify.sh"
cmp geometry.diff "$here/geometry.diff"
cmp samples.tsv "$here/samples.tsv"
cmp clearance.tsv "$here/clearance.tsv"
sh "$here/limits.sh" >limits.tsv
cmp limits.tsv "$here/limits.tsv"
echo "U312 verified rear projection through +130 um and unchanged drill identities."
