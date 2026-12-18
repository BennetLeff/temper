#!/bin/sh
# Both independent builds must match before emitting the observed hashes.
set -eu
study=$(cd "$(dirname "$0")" && pwd)
review=$(cd "$study/.." && pwd)
export review
(cd "$study";shasum -a256 --quiet -c software.sha256)
(cd "$review/input";shasum -a256 --quiet -c results.sha256)
scratch=$(mktemp -d)
export scratch
trap 'rm -rf "$scratch"' EXIT
# Retain the INHIBITED compile guard, runtime symbols and binary comparison.
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$review/' \
    -e '/patch .*firmware-audit\/back.patch/s@back.patch")@back.patch" \&\& patch -s -F0 -p1 -i "$here/input/sample.patch" \&\& patch -s -F0 -p1 -i "$here/expiry/turn.patch") \&\& shasum -a256 --quiet -c "$here/queuebuild/applied.sha256"@' \
    -e 's@shasum -a 256 -c "$hashes"@shasum -a256 induction_cooker.bin induction_cooker.elf bootloader/bootloader.bin partition_table/partition-table.bin >"$scratch/$pass.images"@' \
    "$review/verify-ui.sh" >"$scratch/runner"
grep -Fq 'expiry/turn.patch' "$scratch/runner"
RFQ03_SANITIZE=1 sh "$scratch/runner" "$1" --trial-images
cmp "$scratch/first.images" "$scratch/second.images"
tail -2 "$review/samplebuild/images.sha256" >"$scratch/previous"
tail -2 "$scratch/first.images" | cmp - "$scratch/previous"
if cmp -s "$scratch/first.images" "$review/samplebuild/images.sha256";then exit 1;fi
(cd "$study";shasum -a256 --quiet -c software.sha256)
cat "$scratch/first.images"
echo 'U247 matched two INHIBITED builds including the encoder queue trial.'
