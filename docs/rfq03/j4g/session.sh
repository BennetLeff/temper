#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rustc --edition 2021 --test -O -Dwarnings "$here/guard.rs" -o "$tmp/session"
"$tmp/session" --test-threads=1
