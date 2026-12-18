#!/bin/sh
set -eu
sh "${phase:?}/../retrybuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/blowerretry.*deny.patch/a\
sh "$phase/apply.sh"
' "$1" >"$1.next"
# shellcheck disable=SC2016
grep -Fqx 'sh "$phase/apply.sh"' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
