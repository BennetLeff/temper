#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
rustc --edition=2021 -Dwarnings -O "$here/sense.rs" -o sense
./sense |tee results.txt
diff -u "$here/results.txt" results.txt
