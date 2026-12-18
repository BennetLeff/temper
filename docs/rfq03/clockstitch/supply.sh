#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
# U337 has already moved the one previously disconnected centre. Compare
# actual set identities instead of imposing the early branch's 7,070 pairs.
sed '/^        if radius == 0:/,/^            assert len(pairs)/d' adapters/supply.py >supply_reader.py
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$PWD/verification" LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/supply.py" "$1/oblong/balanced/controller.kicad_pcb" "$PWD/balanced/controller.kicad_pcb" >supply.tsv 2>supply.log || { tail -10 supply.log;exit 1; }
test "$(wc -l <supply.tsv)" -eq 15
