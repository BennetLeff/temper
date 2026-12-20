#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rustc --edition=2021 -Dwarnings policy.rs -o "$tmp/policy"
"$tmp/policy" | tee "$tmp/results.txt"
diff -u results.txt "$tmp/results.txt"
