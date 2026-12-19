#!/usr/bin/env bash
# Only read the original stage15b snapshot. Export and simulate in scratch space.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
root=$(cd "${1:?supply the repository root containing hardware/CURRENT.tsv}" && pwd -P)
base="$root/hardware/native21-stage15b"
work=$(mktemp -d "${TMPDIR:-/tmp}/temper-energy.XXXXXX")
trap 'rm -rf "$work"' EXIT
(
    cd "$root"
    make hardware-baseline-check
    sh scripts/check_hardware_baseline.sh --board "$base/section.kicad_pcb"
)
cd "$work"
export KICAD_CONFIG_HOME="$work/settings"
mkdir settings
cp "$base"/section.kicad_{sch,pro} .
shasum -a 256 --quiet -c - <<'SHA'
2c84b9c635655f9ff33796db300c029e1e6cfcbfacab78aedc4cff9758cfabf3  section.kicad_sch
SHA
kicad-cli sch export netlist --format kicadxml -o section.xml section.kicad_sch >export.log 2>&1 || { cat export.log; exit 1; }
rustc --edition=2021 -D warnings "$here/energy.rs" -o energy
rustc --edition=2021 --test -D warnings "$here/energy.rs" -o mutations
./mutations >mutations.log || { cat mutations.log; exit 1; }
echo 'Rejected 6 KiCad part and pin mutations.'
./energy | tee actual.txt
diff -u "$here/results.txt" actual.txt
