#!/usr/bin/env python3
"""Coil and capacitor values for the single power board, run through the firmware's own loop. Needs cc. About 1 min.
28 A coil limit, 15 A wall limit, a wall-current sensor that reads 2 % high (ideal otherwise). The firmware refuses
28 A and 15 A today, so this builds a temporary copy of its header with the 28 A maximum; it only shows what they would give.
Run: python3 values_1800.py > values_1800.txt"""
import shutil
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import loop_check as lc
t = lc.t
CAPS = ((6, 8), (7, 7), (7, 8), (8, 8))                                # 100 nF parts in group A, group B; the groups are in series
CAP_A, HOUSE = 6.155, 0.85                                              # maker's limit per part at 35 kHz, and the share we use
FULL, LEAST = 1710, 1200


def job(a):
    exe, L, (na, nb), lag = a
    C = 0.1 * na * nb / (na + nb)
    w, trip, amps = {}, [], []
    for k, d in {"pub": {k: v[::10] for k, v in t.SETS["published"].items()}, "sim": t.SETS["simulated"]}.items():
        r = lc.run(exe, lc.tables(d, L, C), 28, lag)
        w[k] = np.where(r[:, 0] == 0, r[:, 1] / t.ETA + t.AUX, 0)
        trip.append(100 * np.mean(r[:, 0] > 0))
        amps.append(r[:, 1].max() / t.ETA / 120 + 0.17)
    ref = w["pub"][50:100]                                             # cast iron, 220 mm base
    s = " | ".join(f"{100 * np.mean(x >= LEAST):3.0f} %" for x in w.values())
    return (f"{L:4.0f} {na}+{nb} {C:.3f} {lag:3d} | {np.percentile(ref, 10):5.0f} {np.median(ref):5.0f} W {100 * np.mean(ref >= FULL):4.0f} % | {s} | "
            f"{max(trip):4.1f} % | {max(x.max() for x in w.values()):.0f} W {max(amps):.1f} A | {29.4 / min(na, nb):.1f} A{'' if 29.4 / min(na, nb) <= HOUSE * CAP_A else ' OVER'}")


if __name__ == "__main__":
    inc = lc.TMP.name + "/include"
    shutil.copytree(lc.P / "include", inc)
    h = open(inc + "/tank_freq.h").read()
    old = "#define TANK_CEILING_MAX_A     24.0f"
    assert h.count(old) == 1
    open(inc + "/tank_freq.h", "w").write(h.replace(old, "#define TANK_CEILING_MAX_A     28.0f"))
    exe = lc.build("-I", inc, "-DWALL_A=15.0f", "-DWALL_SENSOR=0.02")
    jobs = [(exe, L, c, 30) for L in (82, 85, 88, 91, 94) for c in CAPS] + [(exe, 88, (7, 7), g) for g in (45, 40, 35, 25)]
    print("coil uH, parts, uF, lag | reference pan: lowest tenth, median, share >= 1710 W | >= 1200 W: published, simulated pans | trips | most | per part at 29.4 A")
    with ProcessPoolExecutor(5) as ex:
        print("\n".join(ex.map(job, jobs)))
