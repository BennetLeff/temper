#!/bin/sh
# Invoked inside each isolated project, after the good measurements.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
job=$1
kpy=$2
test -f ../.scratch && test -f trial/audit || exit 1
cp -R trial mutation
(
    cd mutation
    pcb="$job.kicad_pcb"
    for failure in faces radius center keepout;do
        case "$failure" in
            faces) expr='/fp_circle .*B.CrtYd/d';why=faces;;
            radius) expr='s/(end [34][.0-9]* 0) (stroke/(end 2.6 0) (stroke/g';why=radius;;
            center) expr='s/fp_circle (center 0 0) (end/fp_circle (center 0.1 0) (end/g';why='off center';;
            keepout) expr='s/(vias not_allowed)/(vias allowed)/g';why='GetDoNotAllowVias';;
        esac
        sed "$expr" "../trial/$pcb" > "$pcb"
        if LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/measure.py" "$job" >rejected.log 2>&1;then exit 1;fi
        if ! grep -q AssertionError rejected.log || ! grep -q "$why" rejected.log;then tail rejected.log;exit 1;fi
    done
)
for kind in drill plot;do
    case "$kind" in
        drill) file="trial/art/$job-NPTH.drl";why='drill coordinates';;
        plot) file="direct/art/$job-F_Mask.gts";why='export mismatch';;
    esac
    mv "$file" saved
    sed 's/^X/X1/' saved > "$file"
    if python3 -IB "$here/artwork.py" "$job" ../holes.tsv >rejected.log 2>&1;then exit 1;fi
    grep -q "AssertionError: $why" rejected.log || { tail rejected.log;exit 1; }
    mv saved "$file"
done
echo "$job rejected six independent geometry and export mutations."
