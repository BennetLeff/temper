#!/bin/sh
set -eu
pan=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
export pan work
trap 'rm -rf "$work"' EXIT
# Retain the U431 pulse, discarded-section and per-read checks. The
# heating timer target and end of the inspected block moved by 0x3c.
# shellcheck disable=SC2016
sed -e 's@../lastbuild/images.sha256@images.sha256@' \
    -e 's/state_pan_det_update/read_pan_or_stop/g' \
    -e 's/ T \$symbol/ [Tt] $symbol/' "$pan/../panpath/inspect.sh" >"$work/inspect"
sed -e 's/4200ae66/4200aea2/g' -e 's/4200ae71/4200aead/g' \
    "$pan/../panbuild/trace.sh" >"$work/updates"
for pass in first second; do
    (
        cd "$1/$pass"/temper-images.*/INHIBITED
        sh "$work/inspect"
        sh "$work/updates"
        sh "$pan/trace.sh"
    ) >"$work/$pass"
done
cmp "$work/first" "$work/second"
cmp "$work/first" "$pan/target.tsv"
cat "$work/first"
echo 'U448 verified the pre-request branch, false support and pulse functions, and four update checks in both ELFs.'
