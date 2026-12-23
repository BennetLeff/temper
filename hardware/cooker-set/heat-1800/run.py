#!/usr/bin/env python3
"""Board heating at the 1800 W point: 28 A in the coil and a chosen wall current, with the power board's own thermal model
(zapote .../round5-native21/b3-ratings/run_basis.py), which is fixed at 13.5 A from the wall. Only that number is changed.
Geometry: stage 55, the parent of s57 and s58. Needs numpy, scipy and that study's git-ignored heat fields.
Run: python3 run.py WALL_AMPS RUNS_FOLDER CASES     e.g. 16.5 /tmp/r c28_h31@61,c28_h27@55   (h in W/m2K on both faces, @ air C)"""
import os, sys
from pathlib import Path
sys.dont_write_bytecode = True
R5 = Path(__file__).resolve().parents[3] / "zapote/power-stage-120v/validation-results/04-board-current-thermal/round5-native21"
for d in ("b3", "b3-convergence", "b3-ratings"):
    sys.path.insert(0, str(R5 / d))
if __name__ == "__main__":
    os.environ["WALL_A"] = sys.argv[1]           # inherited by the worker processes
import run_study
run_study.I_LINE_A = float(os.environ["WALL_A"])
import run_basis

if __name__ == "__main__":
    runs, cases = sys.argv[2], sys.argv[3]
    run_basis.RUNS = Path(runs).resolve() / "cache-parent"
    sys.argv = ["run_basis.py", "--workers", "4", "--cases", cases, "--runs", runs, "--out", runs + "/margins.json"]
    run_basis.main()
