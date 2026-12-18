#!/bin/sh
# Inputs are the retained U337 and U357 directories, in order.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
a=$(cd "${1:?U337}" && pwd)
b=$(cd "${2:?U357}" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
(cd "$here/../stitchedmask"; shasum -a256 --quiet -c results.sha256)
(cd "$here/../maskerror"; shasum -a256 --quiet -c results.sha256)
(cd "$a"; shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256" "$here/../maskangle/native.sha256")
(cd "$b"; shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
sh "$here/run.sh" "$a" "$b" >summary.tsv
for table in summary thermal paired inspection;do
    cmp "$table.tsv" "$here/$table.tsv"
done
rustc --edition 2021 --test -Dwarnings -C overflow-checks=yes priority.rs -o controls
./controls
# Challenge an actual U4 aperture and the net of a secondary opening.
sed -i.bak 's/^X205100000Y-48010000D03/X205101000Y-48010000D03/' F_Paste.gtp
if ./priority >result 2>err;then exit 1;fi
grep -Fq '205101000' err
mv F_Paste.gtp.bak F_Paste.gtp
sed -i.bak '/U8\.3$/s/selv_gnd/wrong/' rim.nm
if ./priority >result 2>err;then exit 1;fi
grep -Fq 'unexpected net' err
echo 'U416 verified all 1335 via sites, 377 reachable opening pairs and six U4 tangencies at 30 um.'
