#!/bin/bash
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
if [[ $# != 1 || ! -f $1 ]]; then
    echo "Usage: bash check.sh compiled-endpoints.tsv" >&2
    exit 2
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$1" "$work/endpoints.tsv"
cd "$work"
rustc --edition 2021 -Dwarnings "$here/paths.rs" -o verify
if ! ngspice -n -b "$here/paths.cir" >solve.log 2>&1 || grep -Eiq 'error|warn|failed|aborted' solve.log; then
    cat solve.log >&2
    exit 1
fi
./verify | tee actual.txt
diff -u "$here/results.txt" actual.txt
