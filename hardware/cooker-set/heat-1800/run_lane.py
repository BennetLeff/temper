#!/usr/bin/env python3
"""run.py's sums with strong air in one lane UNDER the board, below the transistors' copper, and gentle air everywhere else.
The board's model knows such a region on its top face only. Here the same terms go to the bottom face, and no part on top is credited with the lane's air.
Over the lane the top face gets only OVER, the slow air above the board: the case's own h is the mean of both faces, more than that face really has.
Case names stay the model's: c28_h12_jet60@40 means 12 W/m2K on both faces, 60 on the bottom face in LANE, air at 40 C.
Run: OVER=8 python3 run_lane.py WALL_AMPS RUNS_FOLDER CASES   (about 10 min for four cases at once). Read `lane:` lines, not the model's words "top" or "jet"."""
import os, sys, types
sys.dont_write_bytecode = True
from pathlib import Path
R5 = Path(__file__).resolve().parents[3] / "zapote/power-stage-120v/validation-results/04-board-current-thermal/round5-native21"
for d in ("b3", "b3-convergence", "b3-ratings"):
    sys.path.insert(0, str(R5 / d))
if __name__ == "__main__":
    os.environ["WALL_A"] = sys.argv[1]           # inherited by the worker processes
LANE = (0.0, 95.0, 1.2, 24.2)                    # x along the air, y; between the dam's lip and the lane rail in enclosure/box.py
OVER = float(os.environ.get("OVER", "5"))         # W/m2K on the top face there; enclosure/air.py's over() gives more, layout.py and corners.py check that

path = R5 / "b3-convergence/thermal_body.py"
src = path.read_text()
for a, b in (("np.add.at(diag, ids[0][m & board], (h_top - h) * area)", "np.add.at(diag, ids[-1][m & board], (h_top - h) * area); np.add.at(diag, ids[0][m & board], (OVER - h) * area)"),
             ("rhs[ids[0][m & board]] += h_top * pitch_m * pitch_m * t_air", "rhs[ids[-1][m & board]] += h_top * pitch_m * pitch_m * t_air; rhs[ids[0][m & board]] += OVER * pitch_m * pitch_m * t_air"),
             ("region_w = float(h_top * a_cell * (rise[0][sel] - t_air).sum())", "region_w = float(h_top * a_cell * (rise[-1][sel] - t_air).sum()) + float(OVER * a_cell * (rise[0][sel] - t_air).sum())"),
             ("conv_w += region_w - float(conv * rise[0][sel].sum())", "conv_w += region_w - float(conv * (rise[0][sel] + rise[-1][sel]).sum())"),
             ("return self.contains(x, y) or ref in self.credit_refs", "return False")):
    assert src.count(a) == 1, a
    src = src.replace(a, b)
tb = types.ModuleType("thermal_body"); tb.__file__ = str(path)
tb.OVER = OVER
sys.modules["thermal_body"] = tb
exec(compile(src, str(path), "exec"), tb.__dict__)
import run_study
run_study.I_LINE_A = float(os.environ["WALL_A"])
import run_basis
assert run_basis.tb is tb and run_basis.br.tb is tb
run_basis.JET_REGION = LANE

if __name__ == "__main__":
    import json
    runs, cases = sys.argv[2], sys.argv[3]
    run_basis.RUNS = Path(runs).resolve() / "cache-parent"
    sys.argv = ["run_basis.py", "--workers", "4", "--cases", cases, "--runs", runs, "--out", runs + "/margins.json"]
    try:
        run_basis.main()
    finally:
        for c, rows in json.load(open(runs + "/margins.json"))["cases"].items():
            print(f"lane: {c}: " + "; ".join(f"{r['item'].split(' (')[0]} {r['est_c']:.0f} C, {r['margin_k']:+.1f}" for r in [r for r in rows if r["gated"]][:3]))
