#!/bin/sh
# Read-only run against the selected hardware, verified disposable R8 sources and synthetic windows.
set -eu
export LC_ALL=C
trial=$(cd "$(dirname "$0")" && pwd)
export trial
root=$(cd "${1:?original root}" && pwd)
(cd "$root"; shasum -a256 --quiet -c "$trial/../originals.sha256")
(cd "$trial"; shasum -a256 --quiet -c results.sha256)
sh "$trial/../interface/check.sh" "$root" --expect-conflict
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$trial/../input"@' -e '/^# Exercise three versions/,$d' "$trial/../input/check.sh" >"$tmp/run"
grep -Fq 'integrated.sha256' "$tmp/run"
# shellcheck disable=SC2016
printf '%s\n' '. "$trial/run.sh"' >>"$tmp/run"
sh "$tmp/run" "$root"
(cd "$root"; shasum -a256 --quiet -c "$trial/../originals.sha256")
echo 'U471 verified offline CT_ZC window evidence and rejection controls. No pan qualification.'
