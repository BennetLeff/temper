#!/bin/sh
# Native coordinates are in nm. Compare every exported hit on the actual
# micron grid. Reject ties rather than assuming a rounding convention.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export LC_ALL=C
sed '/^awk .*new\[\$3,\$4\]/,$d' "$here/../frontdrill/delta.sh" >native.sh
grep -q '^cmp expected.native post/trial.native$' native.sh
sh native.sh "$1"
awk 'function grid(x){if(x<=0 || x%1000==500)bad++;return int((x+500)/1000)*1000}
NR==FNR{a=grid($3);b=grid($4);if((a,b) in new)bad++
    new[a,b]=grid($5) "\t" grid($6);expected++;next}
($1,$2) in new{n++;print new[$1,$2];delete new[$1,$2];next}
{print} END{exit bad || n!=expected || NR-expected!=1328}' moves.tsv "$1/post/export.nm" >expected.holes
sort expected.holes >ordered
sort post/export.nm|cmp - ordered
