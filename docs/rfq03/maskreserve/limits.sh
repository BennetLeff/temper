#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
sed '1,2d;/^fn inspect(/,$d;s/{BTreeMap, BTreeSet}/BTreeSet/;/^fn near(/,/^}/d' "$here/../stencil/inspect.rs" >shapes.rs
sed '/^fn main()/,/^}/d' "$here/../registerdisk/bounds.rs" >solver.rs
cat "$here/limits.rs" >>solver.rs
rustc --edition 2021 -O -Dwarnings solver.rs -o solver
cp after.tsv geometry.tsv
cp art/rim.art .
./solver
rustc --edition 2021 -O -Dwarnings --test solver.rs -o tests
./tests
mkdir -p control
cp "$1/balanced/geometry.tsv" "$2/plots/rim.art" control/
(cd control;../solver control)
awk 'NR==FNR{if(FNR>1) expected[$1,$2,$3]=$5 FS $6 FS $7;next}
    ($1,$3,$4) in expected {
      if (expected[$1,$3,$4]!=$5 FS $6 FS $7)exit 1
      n++
    }
    END{if(n!=48)exit 1}' "$here/../registerdisk/u325.tsv" control/limits.tsv
