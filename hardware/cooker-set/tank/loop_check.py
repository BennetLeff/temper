#!/usr/bin/env python3
"""Runs the firmware's own frequency loop (tank_freq.c, compiled here) over every pan in tank_design.py. Needs cc. About 10 s.
A Q limit of 14 in place of 10 gave the same table (2026-12-23), so only the shipped 10 is run."""
import subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import tank_design as t
P = t.HERE.parents[2] / "firmware/components/power"
COILS = {"R1": 77.0, "R1+1": 84.6}
LOW = 81.0 * 84.6 / 89.9   # the kept-turn coil when it reads only 81 uH on the bench, the least coil/BUILD.md accepts


def run(exe, d, L, C, I, lag, q, V=120.0):
    k, n = L / t.L_R1, len(d["kl"])
    one = np.ones(n)
    cols = [d["L0"] * k, d["kl"], one * t.F.BETA, d["rac"] * k, one * t.F.GAMMA, d["L0"] * k * d["r40"], d["alpha"], d["C"] * C, one * d.get("kp", t.KP),
            one * d.get("ki", t.KI), one * I, one * lag, one * q, one * V]
    s = "\n".join(" ".join(f"{x:.8g}" for x in r) for r in zip(*cols))
    out = subprocess.run([exe], input=s, text=True, capture_output=True, check=True).stdout
    return np.array([[float(x) for x in l.split()] for l in out.splitlines()])


if __name__ == "__main__":
    tmp = tempfile.TemporaryDirectory()
    exe = tmp.name + "/loop"
    inc = next((t.HERE.parents[2] / "firmware").rglob("tank_freq.h")).parent
    subprocess.run(["cc", "-O2", "-I", str(inc), "-o", exe, str(t.HERE / "loop_run.c"), str(P / "tank_freq.c"), "-lm"], check=True)
    one = lambda kl, r: {"L0": np.full(9, 77.0) * np.repeat([.95, 1, 1.05], 3), "kl": np.full(9, kl), "rac": np.full(9, 0.126), "r40": np.full(9, r / 77),
                         "alpha": np.full(9, 0.6), "C": np.tile([.95, 1, 1.05], 3), "kp": 1.0, "ki": 1.0}
    jobs = [(c, n2, I, lag, q) for c in COILS for n2 in (0, 15, 10) for I in (17.5, 22, 24) for lag in (45, 35) for q in (10,)]

    COILS["low"] = LOW
    jobs += [("low", n2, I, 45, 10) for n2 in (15, 18) for I in (17.5, 22, 24)]

    def job(j):
        c, n2, I, lag, q = j
        C = 0.5 if not n2 else 0.05 * n2 / (0.5 + 0.1 * n2)
        o = {n: run(exe, d, COILS[c], C, I, lag, q) for n, d in t.SETS.items()}
        sp = {n: [run(exe, d, COILS[c], C, I, lag, q, v) for v in (108.0, 120.0, 132.0)] for n, d in (("none", one(1.0, 0.0)), ("alu", one(23.6 / 77, 0.13)))}
        return o, sp
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(job, jobs))
    print("firmware loop, 120 V: wall W p10 / median, share >=1000, >=1200, trips or stops, pan never seen")
    print("coil  n2 ceil lag Q | published                          | simulated                          | no pan: outcome, peak A | aluminium: outcome")
    names = {0: "RUNS", 1: "trips", 2: "overrun", 3: "stops"}
    for j, (o, sp) in zip(jobs, res):
        s = ""
        for a in o.values():
            w = np.where(a[:, 0] == 0, a[:, 2] / t.ETA + t.AUX, 0)
            s += f" | {np.percentile(w, 10):4.0f} {np.median(w):4.0f} {np.mean(w >= 1000):.2f} {np.mean(w >= 1200):.2f} {np.mean(a[:, 0] > 0):.3f} {np.mean(a[:, 6] == 0):.3f}"
        f = lambda rs: "/".join(sorted({names[int(x)] for r in rs for x in r[:, 0]}))
        print(f"{j[0]:5s} {j[1]:2d} {j[2]:4.1f} {j[3]} {j[4]}{s} | {f(sp['none'])} {max(r[:, 5].max() for r in sp['none']):.1f} | {f(sp['alu'])}")
