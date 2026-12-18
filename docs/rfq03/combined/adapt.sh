#!/bin/sh
# Rebase the RTD move list onto the three changed J3 endpoints.
set -eu
test -f .scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$here/../rtd"
sed -e 's/26430000/26570000/g' -e 's/26000000/25930000/g' \
    -e 's/214600000/214650000/g;s/25500000/25525000/g' "$src/edits.tsv" >edits.tsv
sed -e 's/26430000/26570000/g' "$src/apply.py" >apply.py
sed -e 's@../j7/@../j3fit/@g' "$src/verify.rs" >verify.rs
echo '29cc3a7c4f8a0e3a22e2b91548e808864243bec297156480be6bd79cf049e7b5  edits.tsv' | shasum -a 256 --quiet -c -
