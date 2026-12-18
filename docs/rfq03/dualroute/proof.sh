#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
prev=$1
cmp "$prev/post/trial.native" post/trial.native
cmp "$prev/post/planes.tsv" post/planes.tsv
cmp "$prev/samples.tsv" samples.tsv
sed 's/^hole	ct_mon	36200000	52300000$/hole	ct_mon	36335000	52165000/' "$prev/post/trial.nm" | sort >expected
sort post/trial.nm | cmp - expected
sed 's/^36200000	52300000$/36335000	52165000/' "$prev/post/export.nm" | sort >expected
sort post/export.nm|cmp - expected
cmp moves.tsv "$here/../maskreserve/moves.tsv"
mkdir -p rim/balanced
awk 'BEGIN{OFS="\t"}
NR==FNR{x[$1,$2]=$3;y[$1,$2]=$4;next}
$1=="RIM_SENSE" && $2=="B.Cu"{
    for(i=3;i<=5;i+=2){
        k=$i SUBSEP $(i+1)
        if(k in x){if($9!=0)exit 1;$i=x[k];$(i+1)=y[k];n++}
    }
}
{print}END{exit n!=6}' "$here/../rimheadroom/moves.tsv" "$prev/balanced/geometry.tsv" >rim/balanced/geometry.tsv
awk -f "$here/../viascan/model.awk" moves.tsv rim/balanced/geometry.tsv >predicted
sort predicted >expected
sort balanced/geometry.tsv|cmp - expected
sh "$here/../frontdrill/risk.sh" "$PWD/rim"
cmp retained-pairs.tsv "$here/../maskreserve/predicted.tsv"
awk '$1=="sample" && $3<=141000{if($4 || $5)exit 1;n++}
     END{exit n!=568}' extended.tsv
cmp first.tsv "$here/first.tsv"
awk '$1==25&&$2==20&&$3==-15{print $4,$5,$6}' "$here/../rimheadroom/projections.tsv" >reference-rear
awk '$1=="sample"&&$2=="B.Cu"&&$3>=130000{print $3,$4,$5}' extended.tsv|cmp - reference-rear
echo 'U336 verified 568 clear samples, one shifted drill and three revised rim vertices.'
