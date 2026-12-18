#!/bin/sh
# Mutate decoded records to test the geometry checker independently of hashes.
set -eu
mkdir negative
cp ./*.art ./*.nm ./*.native negative/
cd negative
reject(){
    if ../inspect >out 2>err;then echo "accepted $1" >&2;exit 1;fi
    grep -Fq "$2" err || { cat err >&2;exit 1; }
    cp ../moved.art ../moved.native ../moved.nm .
}
cp ../R8.art moved.art
reject mixed-quote 'via total'
cp ../trial.art moved.art
reject stale-drill 'exported center'
awk '$1!="Paste" || $2!="B"' ../moved.art >moved.art
reject lost-bottom 'paste '
awk 'BEGIN{OFS="\t"} $1=="Paste" && $3=="U4" && $4==205095606 {$4+=4394} {print}' ../moved.art >moved.art
reject thermal-grid 'paste U4.41'
awk 'BEGIN{OFS="\t"} $1=="Mask" && $3=="U34" && $4==182600000 && $5==32000000 {$6-=100000} {print}' ../moved.art >moved.art
reject mask 'mask U34.6'
sed '1d' ../moved.native >moved.native
reject missing-collision 'native collisions'
sed 's/^ViaDrill/ComponentDrill/' ../moved.art >moved.art
reject fill-selector 'component drill'
head -1 ../moved.art >>moved.art
reject duplicate 'duplicate flash'
echo 'Rejected eight altered or cross-revision records.'
