#!/bin/sh
# Field selectors below are interpreted by awk.
# shellcheck disable=SC2016
# Exercise the geometry decisions directly, independently of the file hashes.
set -eu
here=$(cd "$(dirname "$0")/offset" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
rustc --edition 2021 -Dwarnings "$here/budget.rs" -o budget
cp "$here/bodies.tsv" "$here/cells.tsv" .
./budget >actual
cmp actual "$here/budget.tsv"
reject(){
    input=$1
    mutation=$2
    expected=$3
    awk -v OFS='\t' "$mutation" "$here/$input.tsv" >"$input.tsv"
    if cmp -s "$input.tsv" "$here/$input.tsv" || ./budget >output 2>error;then
        echo "Missed control $mutation" >&2
        exit 1
    fi
    grep -Fq "$expected" error || { cat error >&2;exit 1; }
    cp "$here/$input.tsv" .
}
# Break the proof by dropping an interior interval, excluding a boundary
# or allowing one witness distance to reach the requested separation.
reject cells 'NR!=8' 'left == right'
reject cells 'NR==2 {$3=21.561} {print}' 'v[2] == 21.56'
reject cells 'NR==7 {$5=1.160} {print}' 'v[4] > 0.'
# Exercise the assembly limits, including a nominal pass with no margin.
reject bodies '$1=="balanced" && $2=="C43" {$8=0.999} {print}' 'value(7) > 1.0'
reject bodies '$1=="balanced" && $2=="C42" {$5=1.160} {print}' 'd - 0.16 > 1.0'
reject bodies '$1=="balanced" && $2=="D3" {$9=1.001} {print}' 'value(8) < 1.0'
reject bodies '$1=="balanced" && $2=="C44" {print} {print}' 'names.insert'
./budget | cmp - "$here/budget.tsv"
echo 'Rejected seven altered STEP witness and clearance records.'
