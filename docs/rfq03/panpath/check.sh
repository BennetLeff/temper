#!/bin/sh
# Reuse U381's verified R8 and U366 construction up to its first variant.
set -eu
export LC_ALL=C
case "$#:${2-}" in 1:|2:--target) ;; *) exit 2 ;; esac
pan=$(cd "$(dirname "$0")" && pwd)
export pan
export probe="$pan/../handoff"
export target="${2:-}"
(cd "$pan"; shasum -a256 --quiet -c results.sha256)
(cd "$probe"; shasum -a256 --quiet -c results.sha256)
(cd "$1"; shasum -a256 --quiet -c "$pan/../originals.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$probe/../input"@' -e '/^for trial in/,$d' "$probe/../input/check.sh" >"$tmp/run"
sed -n '/^shasum .*probe.*inputs.sha256/,/cp ui_esp32.c U366.c/p' "$probe/check.sh" >>"$tmp/run"
grep -Fqx '    cp ui_esp32.c U366.c' "$tmp/run"
# shellcheck disable=SC2016
printf '%s\n' ')' '. "$pan/run.sh"' >>"$tmp/run"
sh "$tmp/run" "${1:?original root}"
echo 'U400 verified unbound startup, mock pan entry, 501 native checks and the disabled pulse path.'
