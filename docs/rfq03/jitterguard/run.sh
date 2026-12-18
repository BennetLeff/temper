#!/bin/sh
set -eu
study=$(cd "$(dirname "$0")" && pwd)
export checkroot="$study"
(cd "$study/../turnguard"; shasum -a256 --quiet -c results.sha256)
(cd "$study/../readphase"; shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study_root=.*@study_root="$checkroot/../readphase"@' \
    -e '/^for mode in compact stagger/,$d' "$study/../readphase/check.sh" >"$tmp"
cat >>"$tmp" <<'TAIL'
guard="$checkroot/../turnguard"
(cd "$work"
patch -s -F0 -p1 -i "$guard/../earlyread/cancel.patch"
shasum -a256 --quiet -c "$guard/../earlyread/patched.sha256"
patch -s -F0 -p1 -i "$study_root/stagger.patch"
shasum -a256 --quiet -c "$guard/combined.sha256"
patch -s -F0 -p1 -i "$guard/release.patch"
shasum -a256 --quiet -c "$guard/patched.sha256")
. "$checkroot/cases.sh"
} >"$work/replay.tsv"
cat "$work/replay.tsv"
cmp "$work/replay.tsv" "$checkroot/results.tsv"
DRIVER
sh "$driver" "${1:?original root}"
TAIL
sh "$tmp" "${1:?original root}"
