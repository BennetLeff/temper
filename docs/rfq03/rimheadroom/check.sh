#!/bin/sh
# Read the existing U324 controller only. No board saves or refills here.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base=$(cd "${1:?U324 directory}" && pwd)
test -f "$base/.scratch"
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$base";shasum -a256 --quiet -c "$here/../rimland/route.sha256" "$here/readers.sha256")
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
ln -s "$base/balanced" balanced
mkdir adapters config
cp "$base/adapters/clock.py" adapters/
cp "$here/cases.tsv" .
export KICAD_CONFIG_HOME="$PWD/config"
sh "$here/project.sh"
cmp projections.tsv "$here/projections.tsv"
# The zero-movement control must reproduce every corresponding U324 reading.
awk '$1=="sample" && $2=="B.Cu" && $3>=130000{print $3,$4,$5}' "$base/extended.tsv" >u324
awk 'NR>1 && $1==0 && $2==0 && $3==0{print $4,$5,$6}' projections.tsv | cmp - u324
sed '/^fn main()/,$d' "$here/../clock/sweep.rs" >test.rs
cat "$here/exposure.rs" >>test.rs
rustc --edition 2021 -O -Dwarnings test.rs -o exposure
./exposure >measured.tsv
cmp measured.tsv "$here/exposure.tsv"
sort balanced/geometry.tsv >before
sort projected.tsv >after
if diff before after >geometry.diff;then exit 1;else test "$?" = 1;fi
cmp geometry.diff "$here/geometry.diff"
identity
echo 'U329 verified 12 rear route trials on the U324 plane and the five predicted trace changes.'
