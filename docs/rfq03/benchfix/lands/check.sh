#!/bin/sh
# Check Bench 1 boards against lands.tsv. Every verdict is computed from the board.
# Exit 0: on each board the open items are exactly its expected set and every part is
# covered; the reference board also keeps its recorded values and verdicts.
#
#   sh check.sh                        both boards from the ZIPs, then the injected errors
#   PCB=/path/x.kicad_pcb sh check.sh  one board (reference or final, chosen by SHA-256)
#   add --audit-only to skip the injected errors
set -eu
here=$(cd "$(dirname "$0")" && pwd)
rfq=$(cd "$here/../.." && pwd)
py=${KICAD_PY:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
REF_SHA=e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780
FINAL_SHA=523c889b217e64c5969d6c678a1298a3dfc98f462c4508a49d6701ea63e4a503
study="$rfq/benchfix/copper/Temper-Bench1-Copper-Study-HOLD.zip"
fixzip="$rfq/benchfix/copper/Temper-Bench1-Copper-Fix-HOLD.zip"

case "${1:-}" in
    --audit-only) selftest=no ;;
    "") selftest=yes ;;
    *) echo "usage: check.sh [--audit-only]"; exit 2 ;;
esac

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha() { shasum -a 256 "$1" | cut -d' ' -f1; }

unzip -q "$rfq/benchparts/Temper-Bench1-Parts-HOLD.zip" assembly/Full-inventory.csv -d "$work/parts"
unzip -q "$rfq/benchio/Temper-Bench1-IO-Study.zip" Temper-Bench1-IO-Study/section.kicad_pcb -d "$work/io"
unzip -q "$study" Temper-Bench1-Copper-Study/section.kicad_pcb -d "$work/final"
unzip -q "$fixzip" assembly/Candidate-BOM.csv -d "$work/fix"
ref="$work/io/Temper-Bench1-IO-Study/section.kicad_pcb"
final="$work/final/Temper-Bench1-Copper-Study/section.kicad_pcb"
[ "$(sha "$ref")" = "$REF_SHA" ] || { echo "PCB in the IO ZIP is not the reviewed e1096a63 board"; exit 1; }
[ "$(sha "$final")" = "$FINAL_SHA" ] || { echo "PCB in the copper ZIP is not the frozen 523c889b board"; exit 1; }

# Final part list: the inventory, with the part numbers of the final packet's BOM laid over it.
inv="$work/parts/assembly/Full-inventory.csv"
python3 -I - "$inv" "$work/fix/assembly/Candidate-BOM.csv" "$work/final-inventory.csv" <<'PY'
import csv, sys
part = {}
for path, name in ((sys.argv[1], "MPN"), (sys.argv[2], "Comment")):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            for ref in row["Designator"].split(","):
                part[ref.strip()] = row[name]
with open(sys.argv[3], "w", newline="") as fh:
    out = csv.writer(fh)
    out.writerow(["Designator", "MPN"])
    out.writerows(sorted(part.items()))
PY

# audit BOARD EXPECTED INVENTORY [extra check.py arguments]
audit() {
    board=$1 expect=$2 list=$3
    shift 3
    echo "== board $(sha "$board") against $(basename "$expect")"
    PYTHONDONTWRITEBYTECODE=1 "$py" -I -B "$here/check.py" --pcb "$board" --lands "$here/lands.tsv" \
        --expect "$expect" --inventory "$list" "$@" >"$work/log" 2>&1 && rc=0 || rc=$?
    grep -vE 'Debug:|wxApp|wxAssert' "$work/log" || true
    [ "$rc" = 0 ] || failed=1
}

audit_ref() {
    if [ "$selftest" = yes ]; then
        audit "$1" "$here/expected-old.tsv" "$inv" --self-test "$work/inject" \
            --self-test-pcb "$ref" --expect-final "$here/expected-final.tsv"
    else
        audit "$1" "$here/expected-old.tsv" "$inv"
    fi
}
audit_final() { audit "$1" "$here/expected-final.tsv" "$work/final-inventory.csv" --changed-ok; }

failed=0
if [ -z "${PCB:-}" ]; then
    audit_final "$final"
    audit_ref "$ref"
else
    case "$(sha "$PCB")" in
        "$REF_SHA") audit_ref "$PCB" ;;
        "$FINAL_SHA") audit_final "$PCB" ;;
        *) echo "unknown board $(sha "$PCB"): expected $REF_SHA or $FINAL_SHA"; exit 2 ;;
    esac
fi
echo "check.sh: $([ "$failed" = 0 ] && echo PASS || echo FAIL)"
exit "$failed"
