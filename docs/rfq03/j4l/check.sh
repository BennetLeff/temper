#!/bin/bash
# No board or power operations. Use fresh scratch copies of both studies.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
export LC_ALL=C
unset PYTHONOPTIMIZE
ulimit -c 0
test "$#" -le 1
if [[ $# == 1 ]]; then
    root=$(cd "$1" && pwd -P)
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256"
        shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
work=$(cd "$work" && pwd -P)
cd "$work"
export KICAD_CONFIG_HOME=$work/settings
mkdir settings
case "$(kicad-cli version)" in
    10.0.4) power_count=89 ;;
    10.0.8) power_count=91 ;;
    *) echo 'Use KiCad CLI 10.0.4 (Mac) or 10.0.8 (Linux)' >&2; exit 1 ;;
esac
(cd "$here/reference" && echo 'a3328cbf5edcb344ce7aff767a107e97559d40ce37e9a7521c48446f29b13778  Temper-J4-K.zip' |shasum -a256 --quiet -c -)
unzip -q "$here/reference/Temper-J4-K.zip"
k="$work/Temper-J4-K"
(cd "$k" && shasum -a256 --quiet -c study.sha256)
python3 -IB "$here/render.py" "$k" "$work/study"
(cd study && shasum -a256 --quiet -c "$here/study.sha256")
native_export() {
    kicad-cli sch export netlist --format kicadxml -o "$2.xml" "$1" >export.log 2>&1 || { cat export.log;exit 1; }
    kicad-cli sch erc --severity-all --format json -o "$3.json" "$1" >erc.log 2>&1 || { cat erc.log;exit 1; }
}
native_export "$k/controller/controller.kicad_sch" controller controller
native_export "$k/power/section.kicad_sch" section section
native_export study/power/section.kicad_sch study/native study/erc
for report in controller section study/erc;do
    count=$power_count
    if [[ $report == controller ]]; then count=28;fi
    jq -e --argjson n "$count" '[.sheets[].violations[]] | length==$n and all(.severity=="warning")' "$report.json" >/dev/null
    jq -S '[.sheets[].violations[]] | sort_by(.type,.items)' "$report.json" >"$report.sorted"
done
cmp section.sorted study/erc.sorted
echo "KiCad $(kicad-cli version). Controller 28 warnings. K and L power match $power_count warnings. Zero ERC errors."
python3 -IB "$here/extract.py" "$k" "$work" "$work/study"
rustc --edition 2021 -Dwarnings -O "$here/guard.rs" -o guard
cd study
../guard > guard.txt
cmp guard.txt "$here/guard.txt"
cmp returns.tsv "$here/returns.tsv"
cat guard.txt
cp study.tsv original
for pin in U1.5 U2.5 U90.2 U91.2 U214.2 U219.1 U220.1 U230.2 U184.6 U196.6;do
    awk -F '\t' -v pin="$pin" 'BEGIN {OFS=FS} $1==pin{$2="wrong_net"}{print}' original >study.tsv
    if ../guard >bad.log 2>&1;then exit 1;fi
    grep -F "terminal $pin" bad.log >/dev/null
done
mv original study.tsv
echo 'Rejected ten altered terminals.'
if [[ $# == 1 ]]; then
    bash "$here/firmware/replay.sh" "$root/worktrees/fw-unified/firmware" "$work/study/returns.tsv"
else
    echo 'Standalone schematic replay only. Owner firmware requires the pinned Mac checkout.'
fi
echo 'Offline only. Keep boards disconnected. No manufacturing release.'
