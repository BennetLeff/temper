#!/usr/bin/env python3
"""Rebuild the UI board layout end to end from the frozen netlist and re-run every gate (from zapote/ui-board).

    python3 layout/make.py             build + route + panel + fab + gates
    python3 layout/make.py --gates     gates only, on the committed pcb/, panel/ and fab/

Steps (each fails the run on error):
  1. layout/footprints.py   project footprints (Temper_UI.pretty)
  2. layout/build.py        place + route ui and tab (KiCad Python via the KiKit venv), pcb/
  3. layout/schematic.py    parity sheets pcb/ui.kicad_sch, pcb/tab.kicad_sch
  4. layout/panel.py        KiKit panel, panel/; then schematic.py panel (panel parity sheet)
  5. layout/fab.py          Gerbers, drill, BOM, CPL, manifest, fab/
  6. layout/gates.py        every gate -> evidence/layout/gates.json
  7. layout/models3d.py     check: every part's 3D model resolves on ui, tab and panel (envelopes in layout/models3d/)
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT = HERE.parent
KIKIT_PY = str(Path.home() / ".local/share/temper/kikit-venv/bin/python")


def step(name, cmd):
    print(f"== {name}", flush=True)
    # a fixed hash seed: Python's per-process string-hash randomisation otherwise reorders sets and dicts of names and
    # with them the order of board items, which changes the Gerbers' aperture numbering (not the copper)
    env = dict(os.environ, PYTHONHASHSEED="0")
    r = subprocess.run(cmd, cwd=UNIT, capture_output=True, text=True, env=env)
    out = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if not any(s in l for s in ("assert", "traits", "Debug:")))
    print(out[-3000:])
    if r.returncode:
        raise SystemExit(f"{name} failed ({r.returncode})")


def main():
    if "--gates" not in sys.argv:
        step("footprints", [sys.executable, "layout/footprints.py"])
        step("build + route", [KIKIT_PY, "-u", "layout/build.py"])
        step("parity sheets", [sys.executable, "layout/schematic.py"])
        step("panel", [KIKIT_PY, "layout/panel.py"])
        step("panel parity sheet", [sys.executable, "layout/schematic.py", "panel", "panel/instances.json"])
        step("fab", [KIKIT_PY, "layout/fab.py"])
    step("gates", [KIKIT_PY, "layout/gates.py"])
    # 2026-11-30: kicad-cli only warns on a missing 3D model; the STEP had silently lost SW1-SW3 and BZ1
    kpy = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
    for b in ("pcb/ui.kicad_pcb", "pcb/tab.kicad_pcb", "panel/panel.kicad_pcb"):
        step(f"3d models {b}", [kpy, "layout/models3d.py", "check", b])
    print("ALL GATES PASS")


if __name__ == "__main__":
    main()
