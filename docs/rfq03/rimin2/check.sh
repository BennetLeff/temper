#!/bin/sh
# Check retained evidence from rimin2/ in disposable replay.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
for d in "$here" "$here/../finegrid" "$here/../rim" "$here/../rimrear" "$here/../rimnext";do
    (cd "$d"; shasum -a256 --quiet -c results.sha256)
done
sh "$here/verify.sh"
cmp geometry.diff "$here/geometry.diff"
cmp samples.tsv "$here/samples.tsv"
cmp clearance.tsv "$here/clearance.tsv"
sh "$here/in2.sh" >in2.tsv
cmp in2.tsv "$here/in2.tsv"
sh "$here/limit.sh" >limits.tsv
cmp limits.tsv "$here/limits.tsv"
