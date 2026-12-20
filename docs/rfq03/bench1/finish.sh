#!/usr/bin/env bash
# Only delete the 12 individually identified tracks from the prior experiment.
set -euo pipefail
h=$(cd "$(dirname "$0")" && pwd -P)
test -f .review
io(){
    "$K" -IB "$@" 2>>io.log || { tail -7 io.log >&2; exit 1; }
}
grep -Fxq 'unconnected 0' fill.log
io "$h/board.py" trim >trim.log
io "$h/../recovery/refill.py" >refill.log
grep -Fxq 'unconnected 0' refill.log
io "$h/board.py" check
io "$h/../recovery/read.py" >dump
io prepare.py export >placed
io "$h/../recovery/copper.py" --all-copper >polys
../spacing |tee geometry.txt
../neck dump
../examine >ports-gaps
../width polys
shasum -a256 section.kicad_{pcb,pro,dru,sch} route.tsv
