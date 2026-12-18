#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
rustc --edition 2021 -Dwarnings -O runner.rs -o "$work/runner"
cd "$work"
./runner coarse >coarse.tsv
./runner fine >fine.tsv
cmp coarse.tsv fine.tsv
cat fine.tsv
