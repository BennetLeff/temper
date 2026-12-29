#!/bin/sh
# Panel R2 from L1: board, schematic, checks and order files. L1 is read from commit 5aa3a0c2f, or from a folder that holds its board/ and fab/.
#   sh build.sh          build in a temporary folder, run every check, and compare with the files here
#   sh build.sh --write  the same, then put the result here
#   L1=FOLDER sh build.sh ...   take L1 from FOLDER
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1 FONTCONFIG_FILE=/dev/null
here=$(cd "$(dirname "$0")" && pwd); app=/Applications/KiCad/KiCad.app/Contents
py=$app/Frameworks/Python.framework/Versions/Current/bin/python3; cli=$app/MacOS/kicad-cli
test "$("$cli" version 2>/dev/null)" = 10.0.4
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; mkdir "$t/kicad"; export KICAD_DOCUMENTS_HOME="$t/kicad"
if [ -z "${L1:-}" ]; then
  mkdir "$t/L1"; (cd "$here" && pre=$(git rev-parse --show-prefix) && cd "$(git rev-parse --show-toplevel)" && git archive "5aa3a0c2f:$pre" board fab) > "$t/L1.tar"; tar xf "$t/L1.tar" -C "$t/L1"; L1=$t/L1
fi
kipy() { "$py" -B "$@" 2> "$t/err" || { grep -v -i -e fontconfig -e wxApp -e "duplicate image" "$t/err" >&2; return 1; }; }
mkdir "$t/R2"; cp -R "$L1/board" "$t/R2/board"; mkdir -p "$t/R2/board/libs/models3d"; cp "$here"/board/libs/models3d/*.step "$t/R2/board/libs/models3d/"
(cd "$t/R2/board" && kipy "$here/edit.py")
cp "$t/R2/board/ui.kicad_pcb" "$t/once.kicad_pcb"; (cd "$t/R2/board" && kipy "$here/edit.py" > "$t/again"); cmp "$t/once.kicad_pcb" "$t/R2/board/ui.kicad_pcb"
kipy "$here/verify.py" "$L1/board/ui.kicad_pcb" "$t/R2/board/ui.kicad_pcb"
if "$py" -B "$here/verify.py" "$L1/board/ui.kicad_pcb" "$t/R2/board/ui.kicad_pcb" --break > "$t/broken" 2> /dev/null; then echo "verify.py missed a swapped button"; exit 1; fi
cd "$t/R2/board"
"$cli" pcb drc --severity-all --all-track-errors --schematic-parity --format json -o "$t/drc.json" ui.kicad_pcb > /dev/null 2>&1
"$cli" sch erc --severity-all --format json -o "$t/erc.json" ui.kicad_sch > /dev/null 2>&1
"$cli" sch erc --severity-all --format json -o "$t/erc1.json" "$L1/board/ui.kicad_sch" > /dev/null 2>&1
python3 -I - "$t" <<'P'
import json, sys, collections
t = sys.argv[1]; d = json.load(open(t + "/drc.json")); n = [len(d[k]) for k in ("violations", "unconnected_items", "schematic_parity")]
print("PASS" if n == [0, 0, 0] else "FAIL", "design rules: %d violations or warnings, %d unconnected, %d differences from the schematic" % tuple(n))
def erc(f): return collections.Counter((v["type"], v["severity"]) for s in json.load(open(f))["sheets"] for v in s["violations"])
new, old = erc(t + "/erc.json"), erc(t + "/erc1.json"); real = {k: v for k, v in new.items() if k[0] != "lib_symbol_issues"}
ok = real == {k: v for k, v in old.items() if k[0] != "lib_symbol_issues"} and not any(k[1] == "error" for k in new)
print("PASS" if ok else "FAIL", "electrical rules: no error; warnings", dict((k[0], v) for k, v in new.items()), "against L1's", dict((k[0], v) for k, v in old.items()))
sys.exit(n != [0, 0, 0] or not ok)
P
mkdir -p "$t/R2/fab/ui"
kipy "$here/fab.py" "$L1/fab/ui" ui.kicad_pcb "$t/R2/fab/ui"
SILK=--subtract-soldermask sh "$here/../power-s59/plot.sh" ui.kicad_pcb "$t/R2/fab/ui/REVIEW-ui.zip"
SILK=--subtract-soldermask sh "$here/../power-s59/plot.sh" --check ui.kicad_pcb "$t/R2/fab/ui/REVIEW-ui.zip"; echo "PASS Gerbers and drills are this board's"
python3 -I "$here/probe_sums.py" | cmp - "$here/probe_sums.txt"
if [ "${1:-}" = --write ]; then
  cp ui.kicad_pcb ui.kicad_sch fp-lib-table "$here/board/"; cp -R libs/. "$here/board/libs/"; cp "$t"/R2/fab/ui/* "$here/fab/ui/"; echo "written to $here"; exit
fi
for f in ui.kicad_pcb ui.kicad_sch fp-lib-table; do cmp "$f" "$here/board/$f"; done; diff -r libs "$here/board/libs"
for f in bom cpl; do cmp "$t/R2/fab/ui/REVIEW-ui-$f.csv" "$here/fab/ui/REVIEW-ui-$f.csv"; done
SILK=--subtract-soldermask sh "$here/../power-s59/plot.sh" --check ui.kicad_pcb "$here/fab/ui/REVIEW-ui.zip"
echo "PASS the files here are what this script makes"
