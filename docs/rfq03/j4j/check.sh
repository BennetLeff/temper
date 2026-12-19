#!/bin/sh
# Check the power and controller exports, then replay on copies of the pinned firmware.
set -eu
export LC_ALL=C
ulimit -c 0
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper checkout}" && pwd)
power=$(cd "${2:?J4-I sheet folder}" && pwd)
ctrl=$(cd "${3:?J4-J controller folder}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$root"
    make hardware-baseline-check
    sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
    shasum -a256 --quiet -c "$here/../originals.sha256"
    shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
(cd "$ctrl" && shasum -a256 --quiet -c "$here/controller.sha256")
cd "$tmp"
mkdir power controller
(cd power && python3 -IB "$here/../j4g/export.py" "$power/i.xml" &&
    shasum -a256 --quiet -c "$here/power.sha256")
(cd controller && python3 -IB "$here/../j4g/export.py" "$ctrl/controller.xml" &&
    shasum -a256 --quiet -c "$here/export.sha256")
rustc -Dwarnings --edition 2021 --cfg j4j "$here/../j4i/paths.rs" -o paths
./paths power controller >paths.txt
cmp "$here/../j4i/paths.txt" paths.txt
cat paths.txt
rustc -Dwarnings --edition 2021 "$here/veto.rs" -o veto
(cd controller && ../veto) > veto.txt
cmp "$here/veto.txt" veto.txt
cat veto.txt
cp controller/xml-pins.tsv original
for pin in U9.2 J4.9 U56.6 U59.3 U61.2 U58.6; do
    awk -F '\t' -v pin="$pin" 'BEGIN{OFS=FS} $1==pin{$2="permit_raw"} {print}' original >controller/xml-pins.tsv
    if (cd controller && ../veto) >failure 2>&1; then exit 1; fi
    grep -Eq 'fanout permit|assertion .* failed: U(56.6|59.3|61.2|58.6)' failure
done
mv original controller/xml-pins.tsv
echo 'Rejected six controller net changes.'
bash "$here/../j4i/firmware/replay.sh" "$root/worktrees/fw-unified/firmware" "$tmp/power" "$tmp/controller" >host.log
cat "$here/../j4i/firmware/results.txt" "$here/../j4i/firmware/linked.txt" "$here/linked.txt" >expected
cmp expected host.log
tail -3 host.log
echo 'J4-J host and schematic replay complete. No PCB, target enable or release.'
