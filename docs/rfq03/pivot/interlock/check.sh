#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
rustc --edition=2021 -Dwarnings interlock.rs -o "$out/check"
"$out/check"
