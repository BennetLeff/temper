#!/bin/sh
# Compare both copies only after checking each against U394, independently
# of the earlier U373 addresses. Require the native pan detector evidence.
set -eu
pan=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
export pan work
trap 'rm -rf "$work"' EXIT
sed 's@../lastbuild/images.sha256@images.sha256@' "$pan/../panpath/inspect.sh" >"$work/inspect"
# shellcheck disable=SC2016
grep -Fq '"$pan/images.sha256"' "$work/inspect"
for pass in first second;do
    (
        cd "$1/$pass"/temper-images.*/INHIBITED
        sh "$work/inspect"
        xtensa-esp32s3-elf-objdump -d --disassemble=state_pan_det_entry induction_cooker.elf >"$work/entry"
        grep -E 'call8.*<(thermal_blower_start_permitted|profile_init_status|show_message_then_transition)>$' "$work/entry"
    ) >"$work/$pass"
done
cmp "$work/first" "$work/second"
cmp "$work/first" "$pan/target.tsv"
cat "$work/first"
echo 'U407 matched both U394 link maps at the pan detector and blower refusal checks.'
