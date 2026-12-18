#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../frontdrill"
export base
sh "$base/geometry.sh" "$1" "$2"
# The parent has three front gaps. Retain all projection checks and require
# zero missing regions at every sampled radius instead of that same result.
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$base"@' -e '/^cmp samples.tsv/,$d' "$base/inspect.sh" >read.sh
sh read.sh "$1" "$2" retained
awk '$1!="sample" || $4!=0 || $5!=0 || $3!=n[$2]*1000{bad=1}{n[$2]++}
    END{exit bad || NR!=524 || n["F.Cu"]!=131 || n["B.Cu"]!=131 || n["In2.Cu"]!=131 || n["In3.Cu"]!=131}' samples.tsv
echo "U324 found zero uncovered rim regions at all 524 sampled positions."
