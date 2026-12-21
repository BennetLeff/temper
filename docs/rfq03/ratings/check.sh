#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$here"
export LC_ALL=C TZ=UTC
test "$#" -eq 1 && [[ $1 == --archive || $1 == --tables ]] || { echo 'Use --tables or --archive' >&2;exit 2; }
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
parent=$(cd ../benchfull && pwd -P)
shasum -a 256 --quiet -c pinned.sha256
if [[ $1 == --archive ]];then
    bash "$parent/check.sh" --archive "$out/replay"
    (cd "$out/replay/parent/Temper-Bench1-IO-Study"
    echo "e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780  section.kicad_pcb" | shasum -a 256 --quiet -c -)
fi
# Check the deliverable, then compare its tables to the tracked copies.
unzip -q "$parent/Temper-Bench1-Full-HOLD.zip" -d "$out/job"
(cd "$out/job";shasum -a 256 --quiet -c CONTENTS.sha256)
for file in Full-inventory.csv Full-CPL.csv Full-BOM.csv Pad-map.csv Extras.csv Top-review.gtp;do
    cmp "$parent/assembly/$file" "$out/job/assembly/$file"
done
rustc --edition 2021 -Dwarnings audit.rs -o "$out/audit"
cd "$out"
cp job/assembly/{Full-inventory.csv,Full-CPL.csv,Full-BOM.csv,Pad-map.csv,Extras.csv,Top-review.gtp} .
cp "$parent/evidence/resolved.tsv" .
./audit
for file in Apertures.tsv Stress.tsv Studs.tsv Entry.svg;do cmp "$file" "$here/$file";done
# Each mutation starts from the archived table. A changed checksum alone does not count.
reject(){
    local name=$1 file=$2 edit=$3 expected=$4
    sed "$edit" "job/assembly/$file" > "$file"
    if cmp -s "$file" "job/assembly/$file";then echo "mutation absent $name";exit 1;fi
    if ./audit >"$name.log" 2>&1;then echo "unexpected acceptance $name";exit 1;fi
    grep -Fq "$expected" "$name.log" || { cat "$name.log";exit 1; }
    cp "job/assembly/$file" .
    echo "Rejected $name"
}
reject bin Full-inventory.csv 's/VOL628A-3X001T/VOL628A-2X001T/' 'source MPN U36'
reject cathode Pad-map.csv '/^D9,1,/s/leg_b-off_l/leg_b-gate_l/' 'net D9.1'
reject rail Pad-map.csv '/^R51,1,/s/sw_a/p_ha/' 'net R51.1'
reject span Pad-map.csv '/^U26,6,/s/p6/n_ls/' 'U26 programmed span'
reject feedback Pad-map.csv '/^R61,2,/s/n_hb/n_ha/' 'net R61.2'
reject split Pad-map.csv '/^R75,2,/s/leg_ret/n_ls/' 'net R75.2'
reject polarity Full-CPL.csv '/^C129,/s/Top,0/Top,180/' 'angle C129'
reject sense Pad-map.csv '/^R5,2,/s/ocp_kelvin_p/hv_ret/' 'net R5.2'
reject pitch Pad-map.csv '/^RV1,2,/s/31.751000/32.751000/' 'RV1 pitch'
reject return Pad-map.csv '/^L1,3,/s/n_filt/l_filt/' 'net L1.3'
reject clip Pad-map.csv '/^F1,1,/s/1.2000,2.5000/1.2000,2.0000/' 'F1 slot'
reject hole Pad-map.csv '/^J1,2,/s/1.3000,1.3000/1.4000,1.4000/' 'inlet drill'
reject stud Pad-map.csv '/^J14,1,/s/1.8500,1.8500/1.6500,1.6500/' 'M4 drill'
reject paste Top-review.gtp '/^X65000000Y-17900000D03/s/X65000000/X65100000/' 'paste position D6'
echo "Rating review $1 reproduced. No ordering or operation released."
