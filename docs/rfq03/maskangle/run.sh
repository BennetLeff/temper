#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cp "$1/plots/rim.art" "$1/plots/rim.nm" "$1/plots/contacts.tsv" "$1/oblong/balanced/controller.kicad_pcb" "$here/solve.rs" .
sed '1,2d;/^fn inspect(/,$d;s/{BTreeMap, BTreeSet}/BTreeSet/;' "$here/../stencil/inspect.rs" >shapes.rs
sed '/^fn signed(/,$d' "$here/../angleart/twist.rs" >inverse.rs
rustc --edition 2021 -O -Dwarnings --test solve.rs -o tests
./tests >tests.log || { cat tests.log >&2;exit 1; }
rustc --edition 2021 -O -Dwarnings solve.rs -o solve
./solve
