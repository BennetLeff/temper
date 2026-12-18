#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=$(cd "${1:?collected results}" && pwd)
shift
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -IB "$here/seal.py" "$out"
rustc --edition 2021 -Dwarnings "$here/audit.rs" -o "$tmp/audit"
"$tmp/audit" "$out" "$@"
