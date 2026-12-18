#!/bin/sh
# Extend U313 with the actual U324 inventory and narrower grid steps.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
cp "$here/../frontdrill/thermal.txt" .
cat "$here/../maskmoves/moves.tsv" "$here/../rimland/moves.tsv" >retained.tsv
sed 's/219/213/g;s/203/201/g' "$here/../maskmoves/candidates.awk" >current.awk
awk -f current.awk "$here/../rimland/mask.tsv" "$here/../rimland/nets.tsv" "$parent/post/trial.nm" >targets.tsv
sed -e '/^fn main()/,$d' -e 's/{collections::BTreeSet, fs}/fs/' "$here/../clock/sweep.rs" >shared.rs
sed -n -e '1p' -e '/^#\[derive(Default)\]/,/^type Key/{ /^type Key/!p; }' "$here/../viaexposure/risk.rs" >>shared.rs
for step in 50 25 10 5;do
   bound=$((1200/step))
   cp shared.rs all.rs
   sed -e 's@fs::read_to_string("post/trial.native").unwrap()@include_str!("targets.tsv")@' \
       -e "s/-24..=24/-$bound..=$bound/g;s/50000[.]/${step}000./g" "$here/../viascan/scan.rs" >>all.rs
   rustc --edition 2021 -O -Dwarnings all.rs -o run
   tmp=$PWD
   (cd "$parent";"$tmp/run") >"moves$step.tsv"
   echo "$step"
   tail -n +34 "moves$step.tsv"
done
cmp retained.tsv moves50.tsv
cmp retained.tsv moves25.tsv
cmp moves10.tsv moves5.tsv
head -33 moves5.tsv |cmp - retained.tsv
# Compare a tighter same-net drill-edge screen on the 5 um grid.
sed 's/0[.]31$/0.315/' all.rs >reserve.rs
grep -q '0[.]315$' reserve.rs
rustc --edition 2021 -O -Dwarnings reserve.rs -o reserve
(cd "$parent";"$tmp/reserve") >retuned.tsv
head -33 retuned.tsv |cmp - retained.tsv
tail -n +34 retuned.tsv >moves.tsv
cmp moves.tsv "$here/moves.tsv"
tail -n +34 moves5.tsv |cmp - "$here/initial.tsv"
sh "$here/../maskmoves/proximity.sh" "$parent"
cmp predicted.tsv "$here/predicted.tsv"
