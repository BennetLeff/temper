#!/bin/sh
# Restore only the last window to 0.200 mm in memory and remeasure the saved route.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch
shasum -a256 --quiet -c "$here/boards.sha256" "$here/../rim/readers.sha256"
sed -e '/^for case in /,/^path = Path/{ /^path = Path/!d; }' \
    -e 's/\[195000, 180000\]/[200000]/' \
    -e 's/(175000 if i == 3 else 195000)/195000/' \
    -e '/^            assert result\[2\]/d' "$here/../rimfront/projection.py" >control.py
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$PWD/preparation" LC_ALL=en_US.UTF-8 "$kpy" -IB control.py >control.log 2>&1 || { tail control.log;exit 1; }
shasum -a256 --quiet -c "$here/boards.sha256"
