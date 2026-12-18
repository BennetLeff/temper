#!/bin/sh
# Apply the two UI patches in series after the U47 checks, in scratch only.
set -eu
study=$(cd "$(dirname "$0")" && pwd)
review=$(cd "$study/.." && pwd)
export review
(cd "$study";shasum -a256 --quiet -c results.sha256)
(cd "$review/input";shasum -a256 --quiet -c results.sha256)
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$review/' \
    -e 's@firmware-audit/images.sha256@samplebuild/images.sha256@' \
    -e '/patch .*firmware-audit\/back.patch/s@back.patch")@back.patch" \&\& patch -s -F0 -p1 -i "$here/input/sample.patch")@' "$review/verify-ui.sh" >"$runner"
grep -Fq 'input/sample.patch' "$runner"
RFQ03_SANITIZE=1 sh "$runner" "$1" --trial-images
echo 'U235 matched two INHIBITED builds with both input patches.'
