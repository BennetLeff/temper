#!/bin/sh
# Check every moved endpoint and ensure the old trace caps remain on each pad.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export LC_ALL=C
prior=$1
cmp "$prior/post/trial.native" post/trial.native
sed 's/^182600000	29300000$/182720000	29420000/' "$prior/post/export.nm"|sort >expected
sort post/export.nm|cmp - expected
awk 'BEGIN{OFS="\t"}
$1=="hole" && $2=="FAN_TACH" && $3==182600000 && $4==29300000 {$3+=120000;$4+=120000;n++}
$9=="R96.1" || $9=="R96.2" {$3+=45000;n++}
$9=="R97.1" || $9=="R97.2" {$3+=100000;$4-=50000;n++}
{print} END{exit n!=5}' "$prior/post/trial.nm" >expected
cmp expected post/trial.nm
cp "$here/moves.tsv" .
awk -f "$here/../viascan/model.awk" moves.tsv "$prior/balanced/geometry.tsv" >model
sort model >expected
sort balanced/geometry.tsv|cmp - expected
sh "$here/../frontdrill/risk.sh" "$prior"
cmp retained-pairs.tsv "$here/retained-pairs.tsv"
# Each old track endpoint lies at the original pad center. A disc centered
# there is inside the translated rounded rectangle if its translated center
# lies inside the rectangular core and its radius is at most the corner radius.
awk 'NR==FNR && $9~/^R9[67][.][12]$/{
    dx=($9~/^R96/?45000:100000);dy=($9~/^R96/?0:-50000)
    if(dx+$7>$5/2 || -dy+$7>$6/2 || $8!="F")bad++
    key=$2 SUBSEP ($3-dx) SUBSEP ($4-dy);rad[key]=$7;name[key]=$9;next}
NR==FNR{next}
$2=="F.Cu"{
    for(i=3;i<=5;i+=2){
        key=$1 SUBSEP $i SUBSEP $(i+1)
        if(key in rad){
            if($7/2>rad[key])bad++
            print name[key],$1,$i,$(i+1),$7,$9
            n++;locked+=$9;seen[name[key]]=1
        }
    }
}
END{exit bad || n!=8 || locked!=1 || length(seen)!=4}' post/trial.nm balanced/geometry.tsv >ends.txt
shasum -a256 --quiet -c "$here/route.sha256"
