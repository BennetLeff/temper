#!/bin/sh
set -eu
pair=$(cd "$(dirname "$0")" && pwd)
export pair
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Reuse the unaltered R8 clone, base assertions and overlay merge.
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$pair/../input"@' -e '/^# Exercise three versions/,$d' "$pair/../input/check.sh" >"$tmp/run"
# shellcheck disable=SC2016
printf '%s\n' 'sh "$pair/probe.sh" "$PWD" "$work" >"$pair_output"' >>"$tmp/run"
pair_output="$tmp/out" sh "$tmp/run" "$1"
cat "$tmp/out"
