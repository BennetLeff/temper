#!/usr/bin/env python3
"""Coil and capacitor choice for the 1200 W target: wall power, current and part stress over two independent pan sets.

Pan sets, neither measured:
  published  round 4 anchors (vendor charts) with the round 5 coupling factors, 180 and 220 mm pans, random draws
  simulated  the R1 coil's field solution (coil-r1-tables.md, copied from branch study/coil-r1), 180 and 240 mm pans, low/nominal/high permeability
The coil is R1 (77 uH installed, no pan) with its turns scaled: L, reflected R and winding R all go as turns squared.
The bank is the board's 5 x 100 nF, optionally in series with a second board of n x 100 nF in the coil's other lead.
First-harmonic model, calibrated against ngspice in round 6. Firmware rules applied: 35 to 60 kHz, lag of at least 45 degrees,
half-cycle current at or under the ceiling, 13.5 A inlet with its 10 % estimator allowance. 120 V.
Needs numpy. About 2 s. Run: python3 tank_design.py > tank_design.txt
"""
import re, sys, json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
R6 = HERE.parents[2] / "zapote/power-stage-120v/validation-results/05-resonant-tank-envelope/round6-full-power"
sys.path.insert(0, str(R6 / "scripts"))
import common6 as M, fha6 as F
cal = json.loads((R6 / "outputs/calibration6.json").read_text())
KP, KI = cal["kp_median"], cal["ki_median"]
V, ETA, AUX, L_R1 = 120.0, 0.93, 20.0, 77.0
RAC_R1 = (0.105, 0.150)          # R1 winding at 100 C 0.110 plus enclosure 0.016, with room for a hotter or poorer winding
INLET_W = (13.5 - 0.17) / 1.10 * ETA * V
IPART = {35e3: 6.155, 40e3: 6.481, 50e3: 7.076, 60e3: 7.55}   # B32643H 100 nF, 20 K rise at 85 C air (c51-bank-source/results/b32643h.json)
FG = np.linspace(35e3, 60e3, 126)[:, None]


def published(n=500):
    out = []
    for ci, pan in enumerate(M.B4.PANS.values()):
        for pj, pd in enumerate((180, 220)):
            fk, fr = M.coupling(M.GEOM, pd)
            d = F.draws(pan, n, np.random.default_rng(7 + 10 * ci + pj), L_R1, fk, fr, 1.0, rac=RAC_R1)
            out.append({**d, "C": d["C"] ** 0 * np.random.default_rng(99 + ci).uniform(0.95, 1.05, n), "beta": np.full(n, F.BETA)})
    return {k: np.concatenate([o[k] for o in out]) for k in out[0]}


def simulated():
    rows = []
    for l in (HERE / "coil-r1-tables.md").read_text().splitlines():
        m = re.match(r"\| R1 \| (\w+) \| (\d+) \| (\d+) \| ([\d.]+) \| ([\d. /]+) \|", l)
        if m and m[1] != "aluminium":
            r = [float(x) for x in m[5].split("/")]
            r40, alpha = (r[2], np.log(r[3] / r[1]) / np.log(5 / 3)) if len(r) == 5 else (r[0], 0.6)
            rows.append((float(m[4]) / L_R1, r40 / L_R1, alpha))
    assert len(rows) == 24, len(rows)
    kl, r40, al = (np.repeat(np.array(c), 9) for c in zip(*rows))
    n = len(rows)
    return {"L0": L_R1 * np.tile(np.repeat([0.95, 1, 1.05], 3), n), "kl": kl, "r40": r40, "alpha": al, "C": np.tile([0.95, 1, 1.05], 3 * n),
            "rac": np.full(9 * n, 0.126), "beta": np.full(9 * n, F.BETA)}


def solve(d, L, C, I, lag=45.0, cap_w=INLET_W):
    k = L / L_R1
    d = {**d, "L0": d["L0"] * k, "rac": d["rac"] * k, "C": d["C"] * C * 1e-6}
    P, i = F.pi_at(d, V, FG, KP, KI)
    Lq, R = F.lr(d, FG)
    X = 2 * np.pi * FG * Lq - 1 / (2 * np.pi * FG * d["C"])
    ok = (P <= cap_w) & (i <= I) & (np.degrees(np.arctan2(X, R)) >= lag)
    j, c = np.where(ok.any(0), ok.argmax(0), len(FG) - 1), np.arange(P.shape[1])
    f, live = FG[j, 0], ok.any(0)
    p, i, R, Lq = P[j, c] * live, i[j, c] * live, R[j, c], Lq[j, c]
    coil = d["rac"] * (f / 40e3) ** F.GAMMA * i * i
    return {"wall": p / ETA + AUX, "pan": p - coil, "i": i, "f": f, "coil": coil, "vcoil": i * 2 * np.pi * f * Lq, "vbank": i / (2 * np.pi * f * 0.475e-6)}


SETS = {"published": published(), "simulated": simulated()}
if __name__ == "__main__":
    print(f"inlet limit: {INLET_W / ETA + AUX:.0f} W at the wall")
    print("coil uH, turns = free of pan, installed; n2 = parts on the second capacitor board, 0 = none")
    print("              |          published pans           |          simulated pans           | worst over both")
    print("  uH turns n2 C uF  I | p10 median  >=1000 >=1200  pan W | p10 median  >=1000 >=1200  pan W | coil W  coil Vrms  part A/limit")
    for I in (17.5, 22.0, 24.0):
        for L in (77, 84.6, 100):
            for n2 in (0, 15, 10, 5):
                C = 0.5 if not n2 else 0.5 * 0.1 * n2 / (0.5 + 0.1 * n2)
                s, worst = "", {}
                for name, d in SETS.items():
                    a = solve(d, L, C, I)
                    w = a["wall"]
                    s += f" | {np.percentile(w, 10):4.0f} {np.median(w):5.0f}   {np.mean(w >= 1000):5.2f}  {np.mean(w >= 1200):5.2f}  {np.median(a['pan']):5.0f}"
                    lim = np.interp(a["f"], list(IPART), list(IPART.values()))
                    for k, v in (("coil", a["coil"]), ("v", a["vcoil"]), ("part", a["i"] * 0.2165 / lim)):
                        worst[k] = max(worst.get(k, 0), v.max())
                print(f"{L:4.1f} {20.94 * (L / 77) ** .5:5.1f} {n2:2d} {C:.3f} {I:4.1f}{s} | {worst['coil']:4.0f} {worst['v']:6.0f} {worst['part']:8.2f}")
