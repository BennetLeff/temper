#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
touch .scratch
export KICAD_CONFIG_HOME="$PWD/config"
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/export.py" "$1" >native.txt 2>reader.log || { tail -12 reader.log;exit 1; }
