#!/usr/bin/env python3
"""What each change towards 1800 W buys, against the numbers in ../REQUIREMENTS.md. Same pans and quick model as tank_design.py.
IDEAL: loop_check.py, which feeds the firmware loop what it would measure, gave about 100 W less at the top for today's design.
Run: python3 power_1800.py > power_1800.txt"""
import re
from pathlib import Path
import numpy as np
import tank_design as t
R = (Path(__file__).resolve().parents[1] / "REQUIREMENTS.md").read_text()
FULL, LEAST, WALL = int(re.search(r"at least (\d+) W", R)[1]), int(re.search(r"\*\*(\d+) W or more", R)[1]), float(re.search(r"never above ([\d.]+) A", R)[1])
AUX_A = 0.17
STEPS = [("today: 24 A, 13.5 A wall, 10 % guess", 24, 45, 13.5, .10), ("+ wall-current sensor (2 %)", 24, 45, 13.5, .02), (f"+ {WALL:g} A wall limit", 24, 45, WALL, .02),
         ("+ 28 A coil", 28, 45, WALL, .02), ("+ 35 degree lag", 28, 35, WALL, .02), ("28 A not used: 24 A, 35 degrees", 24, 35, WALL, .02)]
n = 500                                                         # draws per pan and size; cast iron 180, 220 mm come first
assert next(iter(t.M.B4.PANS)) == "cast_iron"
print(f"required: {FULL} W with the reference pan, {LEAST} W with every pan. Coil 84.6 uH, 0.375 uF\n")
print(f"{'':40s}| reference pan: lowest tenth, median | published: >= {LEAST}, >= {FULL} | simulated: the same | most W")
for name, I, lag, wall, err in STEPS:
    cap = (wall - AUX_A) / (1 + err) * t.ETA * t.V
    w = {k: np.asarray(t.solve(d, 84.6, 0.375, I, lag, cap)["wall"]) for k, d in t.SETS.items()}
    ref = w["published"][n:2 * n]
    s = " | ".join(f"{100 * np.mean(x >= LEAST):4.0f} %, {100 * np.mean(x >= FULL):3.0f} %" for x in w.values())
    print(f"{name:40s}| {np.percentile(ref, 10):5.0f}, {np.median(ref):5.0f} W | {s} | {max(x.max() for x in w.values()):.0f}")
