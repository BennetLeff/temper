#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cp "$1/plots/rim.art" "$1/plots/rim.nm" "$here/fit.rs" .
sed '1,2d;/^fn inspect(/,$d;s/{BTreeMap, BTreeSet}/BTreeSet/;' "$here/../stencil/inspect.rs" >shapes.rs
sed '/^fn signed(/,$d' "$here/../angleart/twist.rs" >inverse.rs
sed '/^impl Pose {$/,$d' "$here/../maskangle/solve.rs" >geometry.rs
rustc --edition 2021 -Dwarnings -O fit.rs -o fit
./fit
