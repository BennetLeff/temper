#!/bin/sh
# Cross-check the power and controller XML exports in a new scratch directory.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
a=$(cd "$1" && pwd)
b=$(cd "$2" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir power controller
(cd power && python3 -IB "$here/../j4g/export.py" "$a/i.xml")
(cd controller && python3 -IB "$here/../j4g/export.py" "$b/controller.xml")
rustc -Dwarnings --edition 2021 "$here/paths.rs" -o paths
./paths power controller >paths.txt
cmp "$here/paths.txt" paths.txt
cat paths.txt
# Spoof a return pin on copies only. Confirm each rejection is specific.
for pin in J4.1 J16.1 U8.7; do
    awk -F '\t' -v pin="$pin" 'BEGIN{OFS=FS} $1==pin{$2="wrong_net"} {print}' controller/xml-pins.tsv >bad.tsv
    mv controller/xml-pins.tsv original
    mv bad.tsv controller/xml-pins.tsv
    if ./paths power controller >failure 2>&1; then exit 1; fi
    grep -Eq 'controller J4.1|fanout of (arm_status|p03)' failure
    mv original controller/xml-pins.tsv
done
echo 'Rejected three altered controller pins.'
