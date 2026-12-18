#!/bin/sh
set -eu
loop=$(cd "$(dirname "$0")" && pwd)
export loop phase="$loop/../panbuild"
for d in panloop panfault panpath blowerretry; do
    (cd "$loop/../$d"; shasum -a256 --quiet -c results.sha256)
done
scratch=$(mktemp -d)
export scratch
trap 'rm -rf "$scratch"' EXIT
# Reuse the verified R8 sandbox. Stop before the independent transport tests.
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$loop/../input"@' -e '/^# Exercise three versions/,$d' "$loop/../input/check.sh" >"$scratch/run"
grep -Fq 'study/src.sha256' "$scratch/run"
# shellcheck disable=SC2016
echo '. "$loop/replay.sh"' >>"$scratch/run"
sh "$scratch/run" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$loop/../originals.sha256")
echo 'U434 verified detector loss and recovery with the C1 host loop and simulated stage.'
