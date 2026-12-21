#!/bin/sh
# Re-run the precharge checks from a clean checkout. Needs python3 (stdlib only), ngspice (45.2 used),
# unzip and shasum. Exits non-zero on any failure.
#   sh check.sh           netlist facts + worst-case subset, under a minute
#   sh check.sh --full    netlist facts + the whole grid, tens of minutes
# Extra arguments go to sweep.py (for example --rpre 470).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
rfq=$(cd "$here/../.." && pwd)
command -v ngspice >/dev/null || { echo "ngspice not found"; exit 2; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$rfq" && shasum -a 256 -c "$here/inputs.sha256")
unzip -q "$rfq/benchio/Temper-Bench1-IO-Study.zip" -d "$tmp/io"
unzip -q "$rfq/benchparts/Temper-Bench1-Parts-HOLD.zip" -d "$tmp/parts"
python3 -B "$here/netlist.py" "$tmp/io/Temper-Bench1-IO-Study/build/default.net" \
  "$tmp/parts/assembly/Full-inventory.csv"
python3 -B "$here/sweep.py" --out "$tmp/results" "$@"
echo "precharge checks passed"
