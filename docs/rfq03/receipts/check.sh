#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=$(cd "${1:?collected results}" && pwd)
shift
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$out"; shasum -a 256 --quiet -c checks.sha256)
rustc --edition 2021 -Dwarnings "$here/audit.rs" -o "$tmp/audit"
"$tmp/audit" "$out" "$@"
