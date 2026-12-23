#!/bin/sh
# Rebuild s58 from the locked s57 project into FOLDER/board. Run: sh build.sh FOLDER
set -eu
here=$(cd "$(dirname "$0")" && pwd)
app=/Applications/KiCad/KiCad.app/Contents
mkdir -p "$1"
rm -rf "$1/board"
cp -R "$here/../power-s57/board" "$1/board"
cd "$1/board"
"$app/Frameworks/Python.framework/Versions/Current/bin/python3" -B "$here/edit.py" 2> ../edit.err || { cat ../edit.err >&2; exit 1; }
