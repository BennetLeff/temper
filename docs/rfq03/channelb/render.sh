#!/usr/bin/env bash
set -euo pipefail
mkdir -p svg
kicad-cli fp export svg -o svg --layers F.Cu --fp DWE0016A_Isolation_ReviewOnly candidate-libs/temper.pretty >pad.log 2>&1 || { cat pad.log; exit 1; }
test -s svg/DWE0016A_Isolation_ReviewOnly.svg
