#!/bin/bash
# Clean-export check (DECISIONS U33/U34, reviews m2 and L1-fix M2): rebuild the UI board unit from a git export of a
# commit and compare every generated file with the committed one.
#
#   bash layout/clean_export_check.sh [REV]          (default REV = HEAD; run from anywhere inside the repository)
#   INJECT_CRASH=verify bash layout/clean_export_check.sh [REV]   (self-test: verify_ui.py crashes; the script must fail)
#
# The export holds zapote/ui-board/ and the four controller files that tools/verify_ui.py and tools/mutate_ui.py read
# (the J7 pin map's independent copies): frozen/default.net, tools/verify_controller.py, DECISIONS.md and
# ENCLOSURE-HANDOFF.md. They are read, never copied into this unit, so the pin map keeps one source.
# The one verify check that compares inputs/firmware/ui_board_map.h with its git object needs the repository: the script
# points GIT_DIR at it for verify and mutate (without it an export gives one check fewer and that check becomes data).
# Every step's exit status counts (set -e, pipefail); every generated file is deleted from the export before the run,
# so nothing stale can compare equal. Needs: python3, KiCad (pcbnew + kicad-cli), the KiKit venv (layout/make.py).
# Not covered: tools/freeze.py --check (needs atopile 0.2.69; run it in the worktree). The export is deleted at the
# end (the disk is nearly full); KEEP=1 keeps it.
set -euo pipefail
REV=${1:-HEAD}
ROOT=$(git rev-parse --show-toplevel)
GITDIR=$(git -C "$ROOT" rev-parse --absolute-git-dir)
OUT=$(mktemp -d "${TMPDIR:-/tmp}/ui-export.XXXXXX")
trap '[ "${KEEP:-0}" = 1 ] || rm -rf "$OUT"' EXIT
C=zapote/controller
git -C "$ROOT" archive "$REV" zapote/ui-board "$C/frozen/default.net" "$C/tools/verify_controller.py" "$C/DECISIONS.md" \
  "$C/ENCLOSURE-HANDOFF.md" | tar -x -C "$OUT"
U="$OUT/zapote/ui-board"
echo "export of $REV ($(git -C "$ROOT" rev-parse --short "$REV")) in $OUT"
cd "$U"
# every file the run regenerates and the comparison below reads
FILES="fab/ui-panel-gerbers.zip fab/bom-jlcpcb.csv fab/cpl-jlcpcb.csv fab/manifest.json pcb/ui.kicad_pcb pcb/tab.kicad_pcb
panel/panel.kicad_pcb pcb/ui.kicad_sch pcb/tab.kicad_sch panel/panel.kicad_sch evidence/layout/gates.json
evidence/layout/route-log.json evidence/layout/drc-ui.json evidence/layout/drc-tab.json evidence/layout/drc-panel.json
evidence/floorplan.json evidence/floorplan.svg evidence/ui_calcs.json evidence/verify.json evidence/mutations.json"
for f in $FILES; do rm -f "$f"; done
if [ "${INJECT_CRASH:-}" = verify ]; then
  # a crash after verify has written its report: the stale-free comparison would still match, so only the exit
  # status can catch it
  python3 - <<'PY'
from pathlib import Path
p = Path("tools/verify_ui.py")
p.write_text(p.read_text().replace("    sys.exit(main())", "    main()\n    raise RuntimeError('INJECTED CRASH (clean_export_check self-test)')"))
PY
  echo "self-test: verify_ui.py will crash after writing evidence/verify.json"
fi
python3 tools/ui_calcs.py --quiet
GIT_DIR="$GITDIR" python3 tools/verify_ui.py > verify.log; tail -1 verify.log
GIT_DIR="$GITDIR" python3 tools/mutate_ui.py > mutate.log; tail -1 mutate.log
python3 tools/floorplan.py > floorplan.log; head -1 floorplan.log
python3 layout/make.py > make.log; grep -E "^GATES|^ALL GATES" make.log
rm -f verify.log mutate.log floorplan.log make.log
bad=0
for f in $FILES; do
  a=$(git -C "$ROOT" show "$REV:zapote/ui-board/$f" | shasum -a 256 | cut -c1-64)
  if [ ! -f "$f" ]; then echo "MISSING  $f"; bad=$((bad + 1)); continue; fi
  b=$(shasum -a 256 < "$f" | cut -c1-64)
  if [ "$a" = "$b" ]; then echo "same  $f  ${b:0:12}"; else echo "DIFF  $f"; bad=$((bad + 1)); fi
done
if [ "$bad" = 0 ]; then echo "CLEAN EXPORT: every generated file equals the commit"; else echo "CLEAN EXPORT: $bad file(s) differ"; exit 1; fi
