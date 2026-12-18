#!/bin/sh
# A failure counts only at the named trace and measured node.
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
here=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/dualveto" "$work/pairvote"
cp ../dualveto/*.inc ../dualveto/*.rs "$work/dualveto"
cp ./*.inc ./*.rs "$work/pairvote"
cd "$work/pairvote"
mkdir simulation
reject() {
    sed "$2" "$here/$1" >"$1"
    if cmp -s "$here/$1" "$1"; then exit 1; fi
    rustc -Dwarnings --edition 2021 -O runner.rs -o runner
    if (cd simulation && ../runner --coarse "$3") >bad 2>&1; then echo "Accepted $2"; exit 1; fi
    if ! grep -F "$4" bad | grep -Fq 'measured'; then tail bad; exit 1; fi
    cp "$here/$1" "$1"
}
reject pair.inc 's/aMemAB one cb/aMemAB one ca/' startup 'startup_quick_Pair_Mask_a allow1'
reject pair.inc 's/aMemBA one ca/aMemBA one cb/' startup 'startup_quick_Pair_Dis_b allow1'
reject local.inc 's/qa qab/qa qb/' copies 'lost_copy_quick_Local_B locked'
reject local.inc 's/qba qb/qa qb/' copies 'lost_copy_quick_Local_A locked'
reject sample.inc 's/aReadyA first_a/aReadyA one/' withdrawal 'loss_quick_Mask_750ns allow1'
reject sample.inc 's/aReadyB first_b/aReadyB one/' withdrawal 'loss_quick_None_900ns allow1'
reject quiet.inc 's/busy ~quiet_a ~quiet_b/busy busy/' gaps 'gap_quick_40ns_quiet locked'
reject quiet.inc 's/late raw bus/late bus/' gaps 'gap_quick_2000ns_quiet_fault locked'
reject duration.inc 's/low_a_bad high_a_bad low_b_bad high_b_bad\] lost/low_a_bad low_a_bad low_b_bad high_b_bad] lost/' duration 'duration_quick_None_a_hightrue stopped'
reject duration.inc 's/low_a_bad high_a_bad low_b_bad high_b_bad\] lost/low_a_bad high_a_bad high_b_bad high_b_bad] lost/' duration 'duration_quick_None_b_highfalse stopped'
echo 'Ten approval, timeout, clock and reset mutations rejected at the expected observations.'
