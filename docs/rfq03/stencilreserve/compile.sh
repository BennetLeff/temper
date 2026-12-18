#!/bin/sh
# Preserve U274's polygon reader, rotation and swept chord bounds. The old
# trial had three tools in row order 2,0,1. U357 reordered them to 0,1,2.
# The new plot has one unique tool per opening.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cp "$here/outline.rs" "$here/inspect.rs" .
sed -e '/^fn evaluate(/,$d' -e 's/=48/=last/g' -e 's/> 48/> last/g' \
    -e 's/id - 2/id - (last - 46)/g' \
    -e 's/if custom { 3 }/if custom { last - 45 }/g' \
    -e '/^fn parse(/a\
    let last = if equal {48} else {54};
'   -e 's/let row = .*% 3.*;/let row = (i%3) as i64;/' \
    -e '/^                want.sort_by_key/a\
                if !equal {want = outline::outline(i).into_iter().map(|(x,y)|(x*1000,y*1000)).collect();}
' "$here/../scallop/verify.rs" >polygon.rs
sed -n '/^const R:/,/^}/p' "$here/../maskpriority/priority.rs" >motion.rs
rustc -Dwarnings -C overflow-checks=yes --edition 2021 -O inspect.rs -o inspect
