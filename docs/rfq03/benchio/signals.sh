#!/usr/bin/env bash
# Run in the check.sh workspace, after exporting fresh KiCad XML and board geometry.
set -euo pipefail
n=$(cd "$(dirname "$0")" && pwd -P)
s=$n/../benchproof
mkdir signals
cp "$s"/{supervisor,guard}.rs signals/
awk -v OFS='\t' '$1=="J11"{for(i=3;i<=8;i++)if(i!=4)$i="j11_"$i}1' "$s/boundary.tsv" >signals/boundary.tsv
awk -v OFS='\t' 'NR==FNR{part[$1]=$2;next}
    $1!="J11" {printf "%s\t%s",$1,part[$1]; for(i=2;i<=NF;i++)printf "\t%s",$i;print ""}' "$n/parts.tsv" "$n/ports.tsv" >>signals/boundary.tsv
cp "$s"/{trials,access}.rs "$n/stop.rs" signals/
(cd signals;patch -s -F0 -p1 -i "$n/signals.patch")
for t in trials access;do
    rustc --edition 2021 -Dwarnings -O "signals/$t.rs" -o "$t"
    (cd trial; "../$t" >"$t.out")
done
cmp trial/sequence.tsv "$s/sequence.tsv"
cmp trial/trials.out "$n/trials.txt"
cmp trial/access.out "$n/access.tsv"
rustc --edition 2021 -Dwarnings -O "$n/edges.rs" -o edges
./edges |cmp - "$n/edges.tsv"
rustc --edition 2021 -Dwarnings -O "$n/guide.rs" -o guide
./guide
cmp probes.svg "$n/probes.svg"
cmp commands.tsv "$n/commands.tsv"
rustc --edition 2021 -Dwarnings -O "$n/field.rs" -o field
./field |cmp - "$n/field.tsv"
# Quantities refer to fitted positions. Stock is a dated observation.
counts(){
    awk -F '\t' 'NR==FNR {mpn[$4]=1;next}
        ($2 in mpn)&&$1!="C208" {q[$2]++}
        END {for(m in mpn)print m,q[m]+0}' <(tail -n +2 "$n/jlc.tsv") "$1" |sort
}
counts "$n/parts.tsv" |cmp - <(awk -F '\t' 'NR>1{print $4,$7}' "$n/jlc.tsv" |sort)
counts trial/new.tsv |cmp - <(awk -F '\t' 'NR>1{print $4,$8}' "$n/jlc.tsv" |sort)
