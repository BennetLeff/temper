#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root with original worktrees}" && pwd)
verify_inputs(){
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    (cd "$root"; shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../protection/inputs.sha256")
    (cd "$root/worktrees/fw-unified/firmware"
     grep '  components/power/n21_hw_esp32.c$' "$here/../history/inputs.sha256" | shasum -a256 --quiet -c -
     grep -Fq 'esp_rom_delay_us(20);' components/power/n21_hw_esp32.c)
}
verify_inputs
# Check both KiCad exports, numbered pads, part identities and raw latch model.
sh "$here/../pairing/check.sh" "$root"
cd "$here"
grep -Fxq 'all_good U24.4 U20.6' ../protection/controller.txt
grep -Fxq 'IL_RESET_N U4.10 R68.2 U24.5' ../protection/controller.txt
grep -Fxq 'reset_clock U24.6 U20.1' ../protection/controller.txt
grep -Fxq 'PERMIT_LATCH U20.5 U37.1 R71.1' ../protection/controller.txt
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
rustc --edition 2021 -Dwarnings "$here/verify.rs" -o verify
cp "$here/receiver.inc" .
./verify >result
cmp result "$here/results.tsv"
cat result
reject(){
    sed "$2" "$here/receiver.inc" >receiver.inc
    if cmp -s receiver.inc "$here/receiver.inc"; then exit 1; fi
    if ./verify "$1" >changed 2>&1; then echo "Accepted altered circuit $1"; exit 1; fi
    grep -Fq "$1 $3 observed" changed || { cat changed; exit 1; }
}
reject recovered_400_600 's/^aEdge armed /aEdge one /' never
reject late_40ns 's/^aKill \[~g ~m ~p\]/aKill [~m ~p]/' never
reject narrow 's/^aLow3 low2 /aLow3 pending /;s/^abLow3 blow2 /abLow3 pending /' never
reject fast_A_silent 's/^aReady \[done bdone\]/aReady [done done]/' never
reject fast_B_silent 's/^aReady \[done bdone\]/aReady [bdone bdone]/' never
reject veto_run 's/^aBlock \[clear en\]/aBlock [clear clear]/' never
reject power_recovery 's/^aKill \[~g ~m ~p\]/aKill [~g ~m]/' never
reject stalled_clock 's/^aKill \[~g ~m ~p\]/aKill [~g ~p]/' after
verify_inputs
echo 'U474 verified continuous-health qualification, fresh reset and loss of coverage in an offline circuit. Keep the hold.'
