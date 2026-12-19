#!/usr/bin/env bash
# Exercise the patched owner binding and power service on a private host copy.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
fw=$(cd "${1:?Pass fw-unified/firmware}" && pwd -P)
i=$here/../../j4i/firmware
j=$here/../../j4j
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ulimit -c 0
export TMPDIR="$tmp"
originals() { (cd "$fw" && shasum -a256 --quiet -c "$i/inputs.sha256"); }
originals
mkdir "$tmp/source"
cd "$tmp/source"
while read -r hash file; do
    mkdir -p "$(dirname "$file")"
    cp "$fw/$file" "$file"
done <"$i/inputs.sha256"
shasum -a256 --quiet -c "$i/inputs.sha256"
patch -s -F0 -p1 <"$i/j11.patch"
shasum -a256 --quiet -c "$i/patched.sha256"
patch -s -F0 -p1 <"$i/timestamp.patch"
shasum -a256 --quiet -c "$i/timestamp.sha256"
patch -s -F0 -p1 <"$j/readback.patch"
shasum -a256 --quiet -c "$j/readback.sha256"
clang -std=gnu11 -DHOST_BUILD -UNDEBUG -Wall -Wextra -Werror \
    -Icomponents/power/include -Icomponents/hal/include -Itest -I"$i" \
    -fsanitize=address,undefined -fno-sanitize-recover=all \
    components/power/{n21_binding,n21_signal,power_service,fullbridge_adapter,burst_scheduler,input_limits,blower_aux,line_zc,tank_freq,energy_link,energy_supervisor}.c \
    "$here/withdraw.c" "$i/p03.c" components/hal/controller_board.c -lm -o "$tmp/test"
"$tmp/test" "${2:-$here/../returns.tsv}" > "$tmp/result"
originals
cat "$tmp/result"
diff -u "$here/results.txt" "$tmp/result"
