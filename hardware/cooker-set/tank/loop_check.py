#!/usr/bin/env python3
"""Runs the firmware's own frequency loop (tank_freq.c, compiled here) over the pans of tank_design.py. Needs cc. About 20 s.

The loop is fed what the firmware would measure, not the true values: the current's zero crossing with all harmonics, the total
rms, and the firmware's own power estimate (method by the pre-mortem reviewer, 2026-12-23; the first version fed ideal values
and gave 100 to 150 W too much at the top). Inlet: 13.5 A limit, 10 % estimator allowance, and AUX for the board supply and fans.
"""
import subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import tank_design as t
P = t.HERE.parents[2] / "firmware/components/power"
AUX = 0.49                       # A, firmware's allowance with CONFIG_TEMPER_BENCH_COOKER (blower_aux.c); the product blower's is 0.89
FG, NH, TH = np.arange(35000, 60001, 250.0), np.arange(1, 42, 2), np.linspace(0, np.pi, 721)


def tables(d, L, C):
    """Per pan and frequency: f, zero-crossing lag, rms, estimated power, true power, peak. 120 V."""
    k, n, vpk = L / t.L_R1, len(d["kl"]), 120 * 2 ** .5
    L0, rac, cf = d["L0"] * k, d["rac"] * k, d["C"] * C * 1e-6
    out = np.zeros((n, len(FG), 6))
    for j, f in enumerate(FG):
        fr = f * NH[None, :] / 40e3
        Lh = L0[:, None] * 1e-6 * d["kl"][:, None] * fr ** t.F.BETA
        Rh = rac[:, None] * fr ** t.F.GAMMA + L0[:, None] * d["r40"][:, None] * fr ** d["alpha"][:, None]
        w = 2 * np.pi * f * NH[None, :]
        Xh = w * Lh - 1 / (w * cf[:, None])
        ih = 4 * vpk / (np.pi * NH[None, :]) / np.hypot(Rh, Xh)          # amplitudes at the line crest
        i = (np.sin(NH[None, None, :] * TH[None, :, None] - np.arctan2(Xh, Rh)[:, None, :]) * ih[:, None, :]).sum(2)
        up = (i[:, :-1] < 0) & (i[:, 1:] >= 0)
        m = up.argmax(1)
        a, b = i[np.arange(n), m], i[np.arange(n), m + 1]
        zc = np.where(up.any(1), TH[m] + TH[1] * -a / np.where(b == a, 1, b - a), 0.0)
        zc = np.where(i[:, 0] >= 0, -0.01, zc)                          # already positive at the edge: leading
        crest = np.sqrt((ih ** 2).sum(1) / 2)
        out[:, j] = np.stack([np.full(n, f), zc, crest / 2 ** .5, 0.900316316 * vpk * crest * np.maximum(np.cos(zc), 0.001) / 2,
                              (ih ** 2 / 2 * Rh).sum(1) / 2, abs(i).max(1)], 1)
    return out


def run(exe, tab, I, lag, V=120.0, step=125, start=60000, noise=0.0):
    s = "\n".join(f"{I} {lag} 10 {AUX} {V} {len(FG)} {step} {start} {noise}\n" + "\n".join(" ".join(f"{x:.7g}" for x in r) for r in p) for p in tab)
    o = subprocess.run([exe], input=s + "\n", text=True, capture_output=True, check=True).stdout
    return np.array([[float(x) for x in l.split()] for l in o.splitlines()])


PUB = {k: v[::5] for k, v in t.SETS["published"].items()}                # every fifth of 5000 draws
TMP = tempfile.TemporaryDirectory()


def build(*flags):
    exe = TMP.name + "/loop"
    subprocess.run(["cc", "-O2", *flags, "-DCONFIG_TEMPER_BENCH_COOKER=1", "-I", str(P / "include"), "-o", exe, str(t.HERE / "loop_run.c"), str(P / "tank_freq.c"), "-lm"], check=True)
    return exe


if __name__ == "__main__":
    exe, pub = build(), PUB
    one = lambda kl, r: {"L0": 77.0 * np.repeat([.95, 1, 1.05], 3), "kl": np.full(9, kl), "rac": np.full(9, 0.126), "r40": np.full(9, r / 77),
                         "alpha": np.full(9, 0.6), "C": np.tile([.95, 1, 1.05], 3)}
    sets = {"pub": pub, "sim": t.SETS["simulated"], "none": one(1.0, 0.0), "alu": one(23.6 / 77, 0.13)}
    tanks = [("R1, board bank", 77.0, 0.5), ("chosen", 84.6, 0.375), ("chosen, 10 parts", 84.6, 1 / 3), ("chosen, wooden box", 89.9, 0.375),
             ("reads 81 uH", 81.0, 0.375), ("reads 81, 18 parts", 81.0, 0.9 / 2.3)]

    names = {0: "RUNS", 1: "trips", 2: "overrun", 3: "stops", 4: "inlet trip"}

    def job(tank):
        name, L, C = tank
        T = {k: tables(d, L, C) for k, d in sets.items()}
        lines = []
        for I in (17.5, 22.0, 24.0):
            for lag in (45, 35) if name == "chosen" else (45,):
                s = f"{name:18s} {I:4.1f} {lag}"
                for k in ("pub", "sim"):
                    a = run(exe, T[k], I, lag)
                    w = np.where(a[:, 0] == 0, a[:, 1] / t.ETA + t.AUX, 0)
                    s += f" | {np.percentile(w, 10):4.0f} {np.median(w):4.0f} {w.max():4.0f} {np.mean(w >= 1000):.2f} {np.mean(w >= 1200):.2f} {np.mean(a[:, 0] > 0):.3f} {np.mean(a[:, 3] == 0):.3f}"
                for k in ("none", "alu"):
                    r = np.concatenate([run(exe, T[k], I, lag, v) for v in (108.0, 120.0, 132.0)])
                    s += " | " + "/".join(sorted({names[int(x)] for x in r[:, 0]})) + (f" {r[:, 2].max():.1f}" if k == "none" else "")
                lines.append(s)
        return lines
    print("firmware loop, 120 V: wall W p10 / median / most, share >=1000, >=1200, trips or stops, pan never seen")
    print("tank               ceil lag | published pans                          | simulated pans                          | no pan, peak A | aluminium")
    with ThreadPoolExecutor(6) as ex:
        for l in ex.map(job, tanks):
            print("\n".join(l))
