#!/bin/sh
set -eu
trial=$(cd "$(dirname "$0")" && pwd)
export trial pan="$trial/../panpath" phase="$trial/../panbuild"
for dir in panlock panready panpath handoff blowerretry panbuild;do
    (cd "$trial/../$dir"; shasum -a256 --quiet -c results.sha256)
done
(cd "$phase"; shasum -a256 --quiet -c software.sha256)
scratch=$(mktemp -d)
export scratch
trap 'rm -rf "$scratch"' EXIT
# Reuse the U366 input construction in a fresh copy.
# shellcheck disable=SC2016
sed -e 's@^age=.*@age="$trial/../stopage"@' -e 's@age/replay.sh@trial/replay.sh@' \
    "$trial/../stopage/setup.sh" >"$scratch/setup"
sh "$scratch/setup" "${1:?original root}"
(cd "$1"; shasum -a256 --quiet -c "$trial/../originals.sha256")
echo 'U446 verified native detector refusal, two Start paths and fault priority with unbound power. Host only.'
