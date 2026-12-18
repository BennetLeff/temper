#!/bin/sh
# Challenge both readers without touching the exported plot or the board.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp center.art center.nm oblong.nm oblong.native "$tmp/"
cp oblong.art "$tmp/control"
cd "$tmp"
reject(){
    if sh "$here/contacts.sh" >out 2>err;then exit 1;fi
    grep -Fq "$1" err || { tail -5 err;exit 1; }
    if sh "$here/../windowmargin/check.sh" oblong.art >out 2>err;then exit 1;fi
    grep -Fq 'unexpected plot differences' err || { head -2 err;exit 1; }
}
# Exchange the two 836 um high windows. Total area and size inventory survive.
awk 'BEGIN{OFS="\t"} $1=="Paste" && $3=="U4" && $5==50810000 && $7==836000 {
    if ($4==205100000 && $6==970000) {$6=971000;a++}
    if ($4==206500000 && $6==971000) {$6=970000;b++}
} {print} END{exit !(a==1 && b==1)}' control >oblong.art
reject 'paste U4.41'
# Move one thermal via by 10 um while retaining count, diameter and plating.
awk 'BEGIN{OFS="\t"} $1=="ViaDrill" && $3==206500000 && $4==50110000 {$3+=10000;n++}
    {print} END{exit n!=1}' control >oblong.art
reject 'exported center'
echo 'U263 rejected an equal-area aperture swap and one shifted drill in both readers.'
