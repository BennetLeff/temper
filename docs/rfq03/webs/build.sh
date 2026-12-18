#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
# Reuse the earlier score function without changing the paired-edge reference.
sed 's/^fn main()/fn original_plan()/' plan.rs >legacy.rs
sed -n '/^fn sites(/,/^}/p' plan.rs | sed 's/fn sites(/fn one_edge(/;s/strict: bool/strict: bool, upper: bool/;s@2., true, width@2., upper, width@;/let z = b.segment/d;s/\.min(z.gap(\&o.shape))//' >>legacy.rs
cp "$here/intervals.rs" .
rustc --edition 2021 -Dwarnings --test -O intervals.rs -o tests
./tests
rustc --edition 2021 -Dwarnings -O intervals.rs -o intervals
./intervals >out
sed '/^board[[:space:]]web_mm/,$d' out | cmp - "${ord:?order}/cam-rfq03/result.txt"
sed -n '/^board[[:space:]]web_mm/,$p' out >counts.tsv
cmp "$here/counts.tsv" counts.tsv
cmp "$here/sites.tsv" sites.tsv
awk -F '\t' 'NR>1 && $3 !~ /,/ && $4!="-" && $5!="-" {
  if ($3!="J10" || $2>4.5 || $6!="-" || $4!=4 || $5!=4) exit 1
  n++
} END {if (NR!=737 || n!=8) exit 1}' counts.tsv
