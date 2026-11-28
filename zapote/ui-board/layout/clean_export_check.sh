#!/bin/sh
# Clean-export check (DECISIONS U33/U34, review m2): rebuild the UI board unit from a git export of a commit and
# compare every generated file with the committed one.
#
#   sh layout/clean_export_check.sh [REV]        (default REV = HEAD; run from anywhere inside the repository)
#
# The export holds exactly two paths: zapote/ui-board/ and zapote/controller/DECISIONS.md. The second is a read-only
# input of tools/verify_ui.py and tools/mutate_ui.py (the controller's C26 J7 pin-map table); it is not copied into
# this unit on purpose, so the pin map has one source. Needs: python3, KiCad 9 (pcbnew + kicad-cli) and the KiKit venv
# (layout/make.py, KIKIT_PY). Not covered: tools/freeze.py --check (needs atopile 0.2.69; run it in the worktree).
# The export is deleted at the end (the disk is nearly full); pass KEEP=1 to keep it.
set -eu
REV=${1:-HEAD}
ROOT=$(git rev-parse --show-toplevel)
OUT=$(mktemp -d "${TMPDIR:-/tmp}/ui-export.XXXXXX")
trap '[ "${KEEP:-0}" = 1 ] || rm -rf "$OUT"' EXIT
git -C "$ROOT" archive "$REV" zapote/ui-board zapote/controller/DECISIONS.md | tar -x -C "$OUT"
U="$OUT/zapote/ui-board"
echo "export of $REV in $OUT"
cd "$U"
python3 tools/verify_ui.py | tail -1
python3 tools/mutate_ui.py | tail -1
python3 tools/floorplan.py | head -1
python3 layout/make.py | grep -E "^(PASS|FAIL)|GATES|ALL GATES"
# every generated file, byte for byte against the commit
FILES="fab/ui-panel-gerbers.zip fab/bom-jlcpcb.csv fab/cpl-jlcpcb.csv fab/manifest.json pcb/ui.kicad_pcb pcb/tab.kicad_pcb
panel/panel.kicad_pcb pcb/ui.kicad_sch pcb/tab.kicad_sch panel/panel.kicad_sch evidence/layout/gates.json
evidence/layout/route-log.json evidence/floorplan.json evidence/verify.json evidence/mutations.json"
bad=0
for f in $FILES; do
  a=$(git -C "$ROOT" show "$REV:zapote/ui-board/$f" | shasum -a 256 | cut -c1-64)
  b=$(shasum -a 256 < "$f" | cut -c1-64)
  if [ "$a" = "$b" ]; then echo "same  $f  ${b%"${b#????????????}"}"; else echo "DIFF  $f"; bad=$((bad + 1)); fi
done
[ "$bad" = 0 ] && echo "CLEAN EXPORT: every generated file equals the commit" || { echo "CLEAN EXPORT: $bad file(s) differ"; exit 1; }
