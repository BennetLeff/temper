#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
rustc --edition=2021 -Dwarnings timing.rs -o "$out/timing"
"$out/timing" | tee "$out/actual"
diff -u results.txt "$out/actual"
