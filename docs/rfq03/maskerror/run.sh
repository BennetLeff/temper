#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cp "$1/plots/rim.art" "$1/plots/rim.nm" "$1/oblong/balanced/controller.kicad_pcb" "$here/error.rs" .
sed '1,2d;/^fn inspect(/,$d;s/{BTreeMap, BTreeSet}/BTreeSet/;' "$here/../stencil/inspect.rs" >shapes.rs
sed '/^fn signed(/,$d' "$here/../angleart/twist.rs" >inverse.rs
sed '/^impl Pose {$/,$d' "$here/../maskangle/solve.rs" >geometry.rs
sed -n '/^use std::collections::BTreeMap;/,/^\/\/ Every angle/p' "$here/../maskangle/solve.rs" >native.rs
sed '/^fn main()/,/^fn count(/{ /^fn count(/!d; }' "$here/../maskdatum/fit.rs" >datum.rs
rustc --edition 2021 -C overflow-checks=yes -Dwarnings -O error.rs -o solve
./solve
