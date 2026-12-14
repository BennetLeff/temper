#!/bin/sh
# Current baseline guard first. All measurements below apply only to historical s57.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Pass the Temper root with Mac worktrees}" && pwd)
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
export LEGACY_HARDWARE=1
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
mfg="$ps/validation-results/08-manufacturing-package/native-21"
board="$mfg/board-of-record-s57"
identity() {
    (cd "$ps"; shasum -a 256 --quiet -c "$here/inputs.sha256")
    (cd "$mfg"; shasum -a 256 --quiet -c owner-items/order/inputs-s57.sha256)
    (cd "$board"; shasum -a 256 --quiet -c SHA256SUMS)
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
spy=${TEMPER_SHAPELY_PYTHON:-$root/output/temper-puck-first-principles/.venv/bin/python}
"$spy" -IB -c 'import shapely; assert shapely.__version__ == "2.2.0"'
test "$(kicad-cli version)" = 10.0.4
copper=native-21/verification/native21s57-all-copper.json.gz
neck=validation-results/02-protection-timing/shoot-through-f1
decision=validation-results/12-decisions/f1-data
mkdir -p native-21/layout native-21/verification "$neck" "$decision"
cp "$ps/native-21/layout/layers21.py" native-21/layout/
cp "$ps/native-21/stackup.json" native-21/
for f in f1_containment.py necks_hole_terminal.py s29_necks.json; do
    cp "$ps/$neck/$f" "$neck/"
done
cp "$ps/$decision/f1_decision.py" "$decision/"
# Replay the original G4 decision on its own pinned inputs.
cp "$ps/$neck/s57_necks_hole.json" "$neck/"
"$spy" -IB "$decision/f1_decision.py" > matrix.log
cmp "$decision/f1_decision.json" "$ps/$decision/f1_decision.json"
rm "$neck/s57_necks_hole.json"
# Require identical original and re-extracted records except the declared PCB hash.
prior=25596d8eff460eabab3c538c83daea0d88eb1135fd7ae1519d8cc30a4f32421a
archive=609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19
compare() {
    grep -Fq "$prior" "$1" && grep -Fq "$archive" "$2" || return 1
    sed "s/$prior/$archive/" "$1" > expected
    cmp expected "$2"
}
"$kpy" -IB "$ps/validation-results/04-board-current-thermal/round4/reextract-b3/extract_geometry.py" \
    "$board/section.kicad_pcb" "$copper" > extract.log 2>&1 || { cat extract.log; exit 1; }
gzip -dc "$ps/$copper" > prior.json
gzip -dc "$copper" > archive.json
compare prior.json archive.json
"$spy" -IB "$neck/necks_hole_terminal.py" s57 > neck.log
compare "$ps/$neck/s57_necks_hole.json" "$neck/s57_necks_hole.json"
echo 's57 replay matched the copper export, path records and historical decision matrix.'
python3 -IB "$here/records.py" "$ps" > good
rustc --edition 2021 -Dwarnings "$here/audit.rs" -o audit
cp good records.tsv
./audit > result
cmp "$here/result.txt" result
cat result
reject() {
    sed "$1" good > records.tsv
    if cmp -s records.tsv good || ./audit > defect 2>&1; then
        echo "Missed change $1"; exit 1
    fi
    grep -Fq "$2" defect
}
reject '/^BOM.Q2./s/Q2/F1/' 'DNP set'
reject '/^NECK.Q2.2./s/2.052/2.561/' 'expected 1089.9'
reject '/^NECK.Q3.2./s/B.Cu/In2.Cu/' 'wrong layer'
reject '/^SEG.hv_ret./s/1$/0/' 'missing path'
reject '/^VIA.leg_ret.40.9.5.5./d' 'via count'
reject '/^VIA.leg_ret.40.9.4.0./d' 'via land count'
reject '/^VIA.hv_ret./s/0\.5\([[:space:]]\)/0.3\1/' 'expected 2341.5'
reject '/^C59.KLDR025/s/1710.0/226.0/' 'clearing basis'
reject '/^MATRIX.CCMR020/s/UNKNOWN/PASS/' "G5 isn't measured"
reject '/^MELT./s/13.5/15.0/' 'carry basis'
reject '/^G4./s/1089.3/1697.7/' 'missing record'
sed 's/1089\.9/1108.0/' "$neck/s57_necks_hole.json" > changed
if compare "$ps/$neck/s57_necks_hole.json" changed > /dev/null; then exit 1; fi
echo 'Rejected twelve altered records.'
identity
