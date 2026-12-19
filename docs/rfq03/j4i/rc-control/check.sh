#!/bin/sh
# Read the archived J4-H baseline and run sensitivity calculations in scratch.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base=$(cd "${1:?Supply the J4-H source folder}" && pwd)
(cd "$base" && shasum -a256 --quiet -c "$here/inputs.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
ngspice -n -b "$base/arm.cir" >baseline.log
awk '/^(early_rise|late_rise|early_fall|late_fall|first_peak|second_peak) +[=]/ {print $1,$3}' baseline.log >arm.txt
cmp arm.txt "$base/arm.txt"
rustc -Dwarnings --edition 2021 -O "$here/screen.rs" -o screen
./screen > results.txt
cmp results.txt "$here/results.txt"
cat results.txt
