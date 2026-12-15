#!/bin/sh
# Original evidence first, then the separate offline integration trial.
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Pass the path to the Temper root with original worktrees}" && pwd)
case $# in 1) ;; 2) test "$2" = --images ;; *) exit 2 ;; esac
order="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
(cd "$root" && make hardware-baseline-check && sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
(cd "$root"; shasum -a 256 --quiet -c "$here/originals.sha256")
(cd "$order"; shasum -a 256 --quiet -c "$here/inputs.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
echo 'Replaying the original review and U22-U26. Historical failures are intentional controls.'
sh "$order/review-rfq03/check.sh"
sh "$order/next-rfq03/check.sh"
echo 'Checking the new offline studies.'
sh "$here/mechanics/check.sh" "$root" --cad > "$work/geometry"
cat "$here/mechanics/results.txt" "$here/mechanics/cad.txt" | cmp - "$work/geometry"
echo 'Support, connector and historical enclosure screens reproduced.'
sh "$here/mechanics/envelope/replay.sh" "$root"
sh "$here/mechanics/retention/check.sh" "$root"
# This succeeds only if the known electrical incompatibility is reproduced.
sh "$here/interface/check.sh" "$root" --expect-conflict
echo 'Separate archived s57 comparison. No revision selected or promoted.'
sh "$here/protection/check.sh" "$root"
sh "$here/clearing/check.sh" "$root"
sh "$here/coordination/check.sh" "$root"
sh "$here/margin/check.sh" "$root"
sh "$here/signals/check.sh" "$root" --history-tests
sh "$here/parts/check.sh" "$order"
rustc --edition=2021 -Dwarnings --test "$here/ui_trace.rs" -o "$work/trace-tests"
"$work/trace-tests"
sh "$here/verify-ui.sh" "$@"
(cd "$root"; shasum -a 256 --quiet -c "$here/originals.sha256")
echo 'RFQ 03 offline replay passed. Stage15b to R8-VIA J4 remains BLOCKED. Physical and supplier checks remain open.'
