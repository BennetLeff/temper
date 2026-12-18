#!/bin/sh
# Compare complete native inventories. Only the named via centers may change.
set -eu
export LC_ALL=C
parent=$1
awk 'BEGIN{OFS="\t"}NR==FNR{new[$2,$3,$4]=$5 OFS $6;expected++;next}
$1=="hole" && (($2,$3,$4) in new){print $1,$2,new[$2,$3,$4];n++;next}
{print} END{exit n!=expected}' moves.tsv "$parent/post/trial.nm" >expected.nm
sort expected.nm >ordered
sort post/trial.nm|cmp - ordered
awk 'NR==FNR{remove[$1,$3,$4]=1;expected++;next}
($4,$1,$2) in remove{n++;next}
{print} END{exit n!=expected}' moves.tsv "$parent/post/trial.native" >expected.native
cmp expected.native post/trial.native
awk 'NR==FNR{new[$3,$4]=$5 "\t" $6;expected++;next}
($1,$2) in new{n++;print new[$1,$2];next}
{print} END{exit n!=expected}' moves.tsv "$parent/post/export.nm" >expected.holes
sort expected.holes >ordered
sort post/export.nm|cmp - ordered
