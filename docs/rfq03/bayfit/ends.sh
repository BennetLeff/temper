#!/usr/bin/env bash
# Exercise KiCad endpoint deletion in memory on one pinned board. No board save.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE
h=$(cd "$(dirname "$0")" && pwd -P)
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
test "$(kicad-cli version)" = 10.0.4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$h"; shasum -a256 --quiet -c archive.sha256)
cd "$tmp"
mkdir -p config/10.0
cp "${KICAD_CONFIG_HOME:-$HOME/Library/Preferences/kicad}"/10.0/{fp-lib-table,sym-lib-table} config/10.0/
echo MaximumThreads=3 > config/10.0/kicad_advanced
export KICAD_CONFIG_HOME=$PWD/config
unzip -q "$h/Temper-PWM-Placement-Study.zip"
cd Temper-PWM-Placement-Study
verify(){
    shasum -a256 --quiet -c manifest.sha256
    shasum -a256 --quiet -c "$h/trial.sha256"
}
verify
touch .review
"$K" -IB "$h/ends.py" >../ends.txt
verify
diff -u "$h/ends.txt" ../ends.txt
echo "Reproduced endpoint test only. Archived copper unchanged."
