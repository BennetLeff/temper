#!/bin/sh
# Rebuild s59 from the locked s58 project into FOLDER/board. Run: sh build.sh FOLDER
set -eu
here=$(cd "$(dirname "$0")" && pwd)
app=/Applications/KiCad/KiCad.app/Contents
mkdir -p "$1"
rm -rf "$1/board"
cp -R "$here/../power-s58/board" "$1/board"
cd "$1/board"
"$app/Frameworks/Python.framework/Versions/Current/bin/python3" -B "$here/edit.py" 2> ../edit.err || { cat ../edit.err >&2; exit 1; }
rm -f "~section.kicad_pro.lck"
