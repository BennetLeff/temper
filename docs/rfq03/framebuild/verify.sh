#!/bin/sh
# Stop at host CTest even if this trial unexpectedly passes.
set -eu
phase=$(cd "$(dirname "$0")" && pwd)
timing="$phase/../turntime"
export phase timing
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$phase/../queuebuild"@' -e '/^RFQ03_SANITIZE/,$d' \
    "$phase/../queuebuild/verify.sh" >"$tmp/driver"
cat >>"$tmp/driver" <<'SH'
sh "$phase/insert.sh" "$scratch/runner"
sed 's/tail -50 test[.]log/cat test.log/; /^ctest --test-dir host/q' "$scratch/runner" >"$scratch/host"
grep -q '^ctest --test-dir host' "$scratch/host"
sh "$scratch/host" "$1" --trial-images
SH
sh "$tmp/driver" "${1:?original root}"
