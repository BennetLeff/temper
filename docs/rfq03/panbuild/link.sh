#!/bin/sh
set -eu
pan=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
export pan work
trap 'rm -rf "$work"' EXIT
# The new shared helper, a local text symbol, now calls the detector.
# shellcheck disable=SC2016
sed -e 's@../lastbuild/images.sha256@images.sha256@' \
    -e 's/state_pan_det_update/read_pan_or_stop/g' \
    -e 's/ T \$symbol/ [Tt] $symbol/' "$pan/../panpath/inspect.sh" >"$work/inspect"
for pass in first second; do
    (
        cd "$1/$pass"/temper-images.*/INHIBITED
        sh "$work/inspect"
        sh "$pan/trace.sh"
    ) >"$work/$pass"
done
cmp "$work/first" "$work/second"
cmp "$work/first" "$pan/target.tsv"
cat "$work/first"
echo 'U430 verified the detector guard, both C1 call sites and pulse refusal in both ELFs.'
