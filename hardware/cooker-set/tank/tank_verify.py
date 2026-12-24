#!/usr/bin/env python3
"""Checks the chosen tank three ways: ngspice against the quick model, the first 200 us after a start, and the empty coil.

Chosen: R1 coil with its spare turn (84.6 uH installed), 0.5 uF on the board in series with 1.5 uF on the capacitor board.
THAT IS THE EARLIER BOARD: s59 has 0.35 uF and about 88 uH, and its aluminium-pan figures are in start_peak.txt.
Needs numpy and ngspice. About a minute. Run: python3 tank_verify.py > tank_verify.txt
"""
import os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import tank_design as t
L, C = 84.6, 0.375
if __name__ == "__main__":
    # 1. ngspice at the solved points: both sets, spread over R, at 22 A
    jobs = []
    for name, d in t.SETS.items():
        a = t.solve(d, L, C, 22.0)
        order = np.argsort(d["r40"])
        for q in (0.0, 0.25, 0.5, 0.75, 1.0):
            j = order[int(q * (len(order) - 1))]
            if a["i"][j] == 0:
                continue
            k = L / t.L_R1
            p = {"L0U": d["L0"][j] * k, "KL40": d["kl"][j], "BETA": t.F.BETA, "Q40": d["rac"][j] / d["L0"][j], "GAMMA": t.F.GAMMA,
                 "R40": d["r40"][j], "ALPHA": d["alpha"][j]}
            jobs.append((name, q, p, d["C"][j] * C * 1e-6, a["f"][j], a["i"][j], a["wall"][j]))
    with ThreadPoolExecutor(min(6, os.cpu_count() or 2)) as ex:
        sims = list(ex.map(lambda x: t.M.RG.sim(x[2], x[3], 120.0, float(x[4])), jobs))
    bad = 0
    print("ngspice check, 22 A ceiling: set, R quantile, kHz | A rms model, ngspice | wall W model, ngspice | peak A | switching current at crest A")
    for (n, q, p, c, f, i, w), m in zip(jobs, sims):
        ws = m["p_avg"] / t.ETA + t.AUX
        ok = abs(m["i_rms"] / i - 1) < 0.03 and abs(ws / w - 1) < 0.03 and m["i_edge"] > 0
        bad += not ok
        print(f"  {n:9s} {q:.2f} {f / 1e3:5.1f} | {i:5.1f} {m['i_rms']:5.1f} | {w:5.0f} {ws:5.0f} | {m['i_pk']:5.1f} | {m['i_edge']:5.1f} {'ok' if ok else 'DIFFERS'}")
    # 2. first 200 us at 60 kHz, started at the crest of 132 V, no soft start: the worst case for the peak trips
    def start(l, c, r):
        dt, i, v, pk = 2e-8, 0.0, 0.0, 0.0
        half = round(0.5 / 60e3 / dt)
        for s in range(10000):
            i += dt * ((187.0 if (s // half) % 2 == 0 else -187.0) - r * i - v) / l
            v += dt * i / c
            pk = max(pk, abs(i))
        return pk
    trip = lambda a: min(2.17 * a + 3, 62)
    print(f"\nstart at 132 V crest, 60 kHz: firmware peak trip {trip(17.5):.0f} / {trip(22):.0f} / {trip(24):.0f} A at 17.5 / 22 / 24 A; hardware trip from 67 A")
    print("  load                         board bank only, R1 | chosen coil and capacitors")
    fr = (60 / 40) ** 0.62
    for name, kl, r in (("simulated, least inductive", 32.9 / 77, 2.09 / 77), ("simulated, cast iron", 46.1 / 77, 4.26 / 77), ("published, lowest", 0.58 * 1.0, 1.39 * .9 / 77),
                        ("no pan", 1.0, 0.016 / 77), ("aluminium pan", 23.6 / 77, 0.13 / 77)):
        o = [start(l * kl * 1e-6, c * 1e-6, l * r * fr + 0.11 * l / 77) for l, c in ((77.0, 0.5), (L, C))]
        print(f"  {name:28s} {o[0]:12.0f} A       | {o[1]:5.0f} A")
    # 3. empty coil: resonance below the 35 kHz floor with 5 % margin, enough current at 60 kHz to be recognised.
    # What the loop then does (clamp at 17.5 A, stop after 2 s) is run in loop_check.py.
    print()
    x = lambda f: 2 * np.pi * f * L * 1e-6 - 1 / (2 * np.pi * f * C * 1e-6)
    f0 = 1 / (2 * np.pi * np.sqrt(L * C)) * 1e6
    print(f"  empty coil: resonance {f0 / 1e3:.1f} kHz (floor {35 / 1.05:.1f}), {108 / x(60e3):.1f} A at 60 kHz, {108 / x(35e3):.1f} A at 35 kHz (recognised from 2.5 A; the loop stops at 17.5 A)")
    bad += not (f0 < 35e3 / 1.05 and 108 / x(60e3) >= 2.5)
    print("\nALL PASS" if not bad else f"\n{bad} CHECKS FAIL")
