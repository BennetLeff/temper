#!/usr/bin/env python3
"""Cooling at 1800 W: how much air the board and heatsink need, and how hot the transistors get. ESTIMATES, nothing measured.
Transistor losses and pad data are bench-sink-r1's own. Run: python3 cooling.py > cooling.txt"""
import math, sys
from pathlib import Path
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parents[3] / "zapote/power-stage-120v/validation-results/11-candidates/bench-sink-r1/scripts"
sys.path.insert(0, str(R))
import bench_thermal as B, bench_params as P
RHO, CP, KA, NU, PR, CFM = 1.09, 1005.0, 0.0285, 1.8e-5, 0.71, 4.719e-4

print("Under the board: 290 mm along the air, 190 mm across. h in W/m2K; 29 is wanted with 50 C air (../heat-1800)")
for gap in (8, 10, 12):
    for v in (3, 4, 5, 6):
        d = 2 * gap / 1000; re = v * d / NU; f = (0.79 * math.log(re) - 1.64) ** -2
        lam = 7.54 * KA / d
        gni = f / 8 * (re - 1000) * PR / (1 + 12.7 * math.sqrt(f / 8) * (PR ** (2 / 3) - 1)) * KA / d if re > 3000 else 0
        dp = (max(f, 96 / re) * 0.29 / d + 1.5) * RHO / 2 * v * v
        print(f"  gap {gap:2d} mm, {v} m/s: {v * 0.19 * gap / 1000 / CFM:4.0f} CFM, {dp:4.0f} Pa, h {max(lam, gni):3.0f}{'' if re > 3000 else ' (laminar)'}")

B.V_PK = 132 * 2 ** .5
B.i_tank = lambda c: 29.4                                              # 28 A plus 5 %
def tj(ts, rcs, f=36e3):
    t = ts + 20
    for _ in range(300):
        p = B.p_fet("Q3", min(t, 400), 28.0, f, "D"); n = ts + p * (P.RTH_JC_FET + rcs)
        if n > 400: return None, p
        t = (t + n) / 2
    return t, p
PAD = next(k for k in P.PADS if "2000" in k)
pad = [B.r_interface(PAD, F, a)[0] + B.shim_stack(a)[0] for a in P.TAB_AREA for F in (45.0, 102.0)]
br1 = 2 * 1.05 * 0.9 * 15.0
print(f"\nTransistors at 29.4 A, clean switching, the present pad and thickest shim ({max(pad):.2f} C/W, its worst case). Aim: 125 C or less")
for ts in (55, 65, 75, 80, 85):
    t, p = tj(ts, max(pad)); tot = 4 * p + br1
    print(f"  heatsink {ts} C: {t:4.0f} C, {p:.0f} W each, {tot:.0f} W in all; heatsink must be {(ts - 40) / tot:.2f} C/W or better with 40 C air")
print(f"  the heatsink's maker gives {P.RSA_NAT} C/W in still air and {P.RSA_FORCED_100CFM} C/W with 100 CFM in a duct")
print("  if switching is not clean (basis A), the transistors run away at this current: the lag limit must protect them")
