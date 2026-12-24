#!/usr/bin/env python3
"""Cooling with several things wrong at once. Uses the formulas of layout.py part 7 (coil, board) and sink.py (heatsink), unchanged.
The ranges are guesses, wide on purpose; the shares are of these draws, not chances for a real cooker. Nothing here is measured.
Run: ~/.local/share/temper/cadenv/bin/python -B corners.py > corners.txt   (needs scipy; about 20 s)"""
import json, math, os, re, sys
import numpy as np
import sink
HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(HERE, "cut/frame.json")))
src = open(os.path.join(HERE, "layout.py")).read()
part = lambda a, b: src[src.index(a):src.index(b, src.index(a))]
one = lambda n: re.search(rf"^{n} = .*$", src, re.M)[0]
G = {"math": math, **F["AIR"]}
exec(part("RHO, CP, MU", "ROOM = 35.0") + part("def flow(", "HD, PITCH, SPOKE") + part("def coil_loss", "COIL_W = 105") + part("def channel", "LOSS_IN"), G)
assert G["flow"].__defaults__ == (0.7,) and G["split"].__defaults__ == (0.7,)

#        name                         good, taken, bad
RANGE = {"room": ("kitchen, C", 20, 35, 40), "back": ("warm air coming round again, C", 3, 5, 10), "fan": ("fans against a line between their two figures", 0.85, 0.7, 0.55),
         "jets": ("jets, uneven flow", 1.1, 1.0, 0.6), "heat": ("heat of coil, board, heatsink", 0.85, 1.0, 1.1), "open": ("openings", 1.0, 1.0, 0.7)}
TAKEN = {k: v[2] for k, v in RANGE.items()}
LIMIT = {"coil": 130.0, "board": 1.0, "transistors": 125.0}


def coil(v):
    G["ROOM"], a_out, a_in = v["room"] + v["back"] - 5, F["AIR"]["a_out"], F["AIR"]["a_in"]
    G["a_out"], G["a_in"] = a_out * v["open"], a_in * v["open"]
    q = G["flow"](102.1, 60.0, G["coil_loss"], v["fan"])
    return G["winding"](q, F["AIR"]["COIL_W"] * v["heat"], v["jets"])[0]


def board(v):
    """Heat transfer there is, over what the board's thermal study needed at that air. 1 or more is enough."""
    G["A_IN"], G["A_OUT"] = F["AIR"]["A_IN"] * v["open"], F["AIR"]["A_OUT"] * v["open"]
    p, a, b = G["split"](299.7, 3 * 50.4, v["fan"])
    warm = v["room"] + v["back"] + 110 * v["heat"] / (G["RHO"] * G["CP"] * (a + b)) / 2
    H = F["AIR"]["HEAT"]
    need = H[0][1] if warm <= H[0][0] else next((y + (z - y) * (warm - x) / (w - x) for (x, y), (w, z) in zip(H, H[1:]) if warm <= w), 99.0)
    return (G["under"](a)[1] + G["over"](b)[2]) / 2 / (need * v["heat"])


SINK = {}


def transistors(v):
    k = (round(v["fan"], 2), round(v["open"], 2), round(v["jets"], 1))
    if k not in SINK:                                                 # rise per share of 88 W; linear in heat and air temperature
        q = sink.flow(202.3, 80.2, derate=k[0], grille=0.65 * k[1])
        out, *_ = sink.solve(q, plate=0.006, uneven=0.8 * min(1.0, 0.5 + k[2] / 2), verbose=False)
        SINK[k] = max(out[n] for n in ("Q2", "Q3", "Q5", "Q6")) - 40
    return 122 + 1.2 * (v["room"] + v["back"] + SINK[k] * v["heat"] - 80) + 42 * (v["heat"] - 1)      # layout.py: 122 C at an 80 C face


JOBS = {"coil": coil, "board": board, "transistors": transistors}
ok = lambda n, x: x >= LIMIT[n] if n == "board" else x <= LIMIT[n]
row = lambda name, v: print(f"  {name:62s} | " + " | ".join(f"{f(v):6.0f} C{' ' if ok(n, f(v)) else '!'}" if n != "board" else f"{f(v):6.2f}{' ' if ok(n, f(v)) else '!'} " for n, f in JOBS.items()))
print("28 A in the coil without end. ! is past the limit. Board: heat transfer there is, over what is needed\n")
print(f"  {'':62s} | coil 130 | board 1 | transistors 125")
row("as designed", TAKEN)
for k, (n, good, taken, bad) in RANGE.items():
    if bad != taken:
        row(f"only {n}: {bad} for {taken}", {**TAKEN, k: bad})
cool = {**TAKEN, "room": 25}
row("kitchen at 25, the rest as designed", cool)
row("kitchen at 25, everything else bad", {k: 25 if k == "room" else v[3] for k, v in RANGE.items()})
row("everything bad", {k: v[3] for k, v in RANGE.items()})
rng = np.random.default_rng(7)
draws = [{k: float(rng.triangular(*(lambda a: (a[0], min(max(v[2], a[0]), a[1]), a[1]))(sorted((v[1], v[3]))))) for k, v in RANGE.items()} for _ in range(400)]
got = {n: np.array([f(v) for v in draws]) for n, f in JOBS.items()}
good = {n: np.array([ok(n, x) for x in g]) for n, g in got.items()}
print("\n400 draws between good and bad, most often near the design's value:")
for n in JOBS:
    g = np.sort(got[n]) if n != "board" else np.sort(got[n])[::-1]
    print(f"  {n:12s} within its limit in {100 * good[n].mean():3.0f} %; middle {np.median(g):.4g}, worst twentieth {g[380]:.4g}")
print(f"  all three    {100 * np.mean(np.logical_and.reduce(list(good.values()))):3.0f} %")
