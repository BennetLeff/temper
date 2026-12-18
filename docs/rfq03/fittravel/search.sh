#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
rustc --edition 2021 -Dwarnings -O "$here/travel.rs" -o "$work/travel"
python3 -IB "$here/bridge.py" "$work/travel" "$@"
