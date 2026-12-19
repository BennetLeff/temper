#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
rustc --edition 2021 -Dwarnings -O --cfg j4h --cfg j4i --test "$here/../j4g/guard.rs" -o supervisor
./supervisor --test-threads=1 --nocapture >events.raw
sed 's/; finished in [0-9.]*s$//' events.raw | sed '/^$/d' >events.txt
cmp "$here/events.txt" events.txt
cat events.txt
rustc --edition 2021 -Dwarnings -O "$here/filter.rs" -o filter
./filter >filter.txt
cmp "$here/filter.txt" filter.txt
cat filter.txt
sh "$here/rc-control/check.sh" "$here/../j4h" >analog.txt
echo 'H arm waveform and rejected analog alternative reproduced.'
# Rejoin each split path on a temporary table. A structural comparator
# alone cannot show that the behavioral tests detect the old fault.
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp xml-parts.tsv supervisor "$dir/"
for case in one_expired_window_cannot_be_hidden_by_live_or_running receiver_loss_during_run; do
    if [ "$case" = receiver_loss_during_run ]; then
        pin=U105.1
        net=bus_fault_iso
        reason='left: (9, true)'
    else
        pin=U167.6
        net=h_a_live
        reason='stale approval U131 after U128 expiry'
    fi
    awk -F '\t' -v p="$pin" -v n="$net" 'BEGIN{OFS=FS} $1==p{$2=n} {print}' xml-pins.tsv >"$dir/xml-pins.tsv"
    if (cd "$dir" && ./supervisor --exact "supervisor::$case") >"$dir/log" 2>&1; then
        echo "Missed shared connection on $pin" >&2
        exit 1
    fi
    grep -Fq "$reason" "$dir/log"
done
echo 'Reconnecting either shared path reproduced its original failure.'
