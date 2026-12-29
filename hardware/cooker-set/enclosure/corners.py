#!/usr/bin/env python3
"""Cooling with several things wrong at once. Uses air.py (coil, board) and sink.py (heatsink), as layout.py part 7 does.
The fans run as the firmware runs them at full power: all out. (WARM matters only if air.SPEED is lowered again.)
Two looks at the board: `board` is C to spare in the older stage 55 model with every part's heat; `copper` the hottest copper of s59 itself, without the transistors' leads.
The ranges are guesses, wide on purpose; the shares are of these draws, not chances for a real cooker. Nothing here is measured.
Run: ~/.local/share/temper/cadenv/bin/python -B corners.py > corners.txt   (needs scipy; about 30 s, six processes, or as many as PROCS says)"""
import json, math, os, re, sys
import numpy as np
import air, board as s59, sink
HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(HERE, "cut/frame.json")))
#        name                         good, taken, bad
RANGE = {"room": ("kitchen, C", 20, 35, 40), "back": ("warm air coming round again, C", 3, 5, 10), "fan": ("fans against a line between their two figures", 0.85, 0.7, 0.55),
         "jets": ("jets, uneven flow", 1.1, 1.0, 0.6), "heat": ("heat of coil, board, heatsink", 0.85, 1.0, 1.1), "open": ("openings", 1.0, 1.0, 0.7),
         "k1": ("relay K1's contact, mohm", 3, 5, 8), "rest": ("cooling by the turns' sides and top against the sum", 1.0, 1.0, 0.5),
         "miss": ("share of the jets' air that misses the turns", 0.05, 0.2, 0.5),
         "strip": ("air at relay K1 against the solved flow", 1.0, 1.0, 0.5)}
TAKEN = {k: v[2] for k, v in RANGE.items()}
LIMIT = {"coil": 130.0, "board": 0.0, "copper": 105.0, "transistors": 125.0}
BOARD_W = 45.0                                          # as layout.py
WARM = (100.0, 69.6)                                    # coil, and hottest face (the sensor reads 4.6 less): firmware box_fans.h is at full speed there. One signal drives both fans.
# The coil's is 15 below its stop at 115, the highest that bringup.py sets, and only after a measured step; at the first stop of 105 the fans are full from 90


def right(v, speed):
    g = dict(F["AIR"])
    _, q = air.right_fan(g, speed, v["fan"], v["open"])
    r = air.coil_heat(q["coil"], g["COIL_W"] * v["heat"], v["jets"], v["room"] + v["back"], g, v["rest"], miss=v["miss"])
    return q, max(r["inner"], r["outer"])


def face(v, speed):
    k = (speed, round(v["fan"], 2), round(v["open"], 2), round(v["jets"], 1))
    if k not in SINK:                                                 # rise per share of 88 W; linear in heat and air temperature
        q = air.left_fan(sink.flow, speed, k[1], k[2])
        out, *_ = sink.solve(q, plate=0.006, uneven=0.8 * min(1.0, 0.5 + k[3] / 2), verbose=False)
        SINK[k] = max(out[n] for n in ("Q2", "Q3", "Q5", "Q6")) - 40
    return v["room"] + v["back"] + SINK[k] * v["heat"]


def speed(v):
    return 1.0 if right(v, air.SPEED)[1] > WARM[0] or face(v, air.SPEED) > WARM[1] else air.SPEED


coil = lambda v: right(v, speed(v))[1]
transistors = lambda v: 122 + 1.2 * (face(v, speed(v)) - 80) + 42 * (v["heat"] - 1)      # layout.py: 122 C at an 80 C face


def board(v):
    """C to spare at the board's tightest spot; -99 where no solved case is weak enough to say."""
    q, _ = right(v, speed(v))
    b = q["lane"] + q["under"] + q["over"]
    warm = v["room"] + v["back"] + BOARD_W * v["heat"] / (air.RHO * air.CP * b) / 2
    m = air.spare(warm, *air.board_h(q))
    return -99.0 if m is None else m - (v["heat"] - 1) * (130 - warm - m)


def copper(v):
    """Hottest copper of s59, C (board.py). With the choke and K1's contact as drawn."""
    s = speed(v)
    return s59.peak(v["room"] + v["back"], right(v, s)[0], heat=v["heat"], mohm=v["k1"], strip=v["strip"])


SINK = {}


JOBS = {"coil": coil, "board": board, "copper": copper, "transistors": transistors}
ok = lambda n, x: x >= LIMIT[n] if n == "board" else x <= LIMIT[n]
cool = {**TAKEN, "room": 25}
ROWS = [("as designed", TAKEN)] + [(f"only {n}: {bad} for {taken}", {**TAKEN, k: bad}) for k, (n, good, taken, bad) in RANGE.items() if bad != taken] + [
    ("kitchen at 25, the rest as designed", cool),
    ("kitchen at 25, everything else bad", {k: 25 if k == "room" else v[3] for k, v in RANGE.items()}),
    ("everything bad", {k: v[3] for k, v in RANGE.items()})]


def one(nv):
    return JOBS[nv[0]](nv[1])


if __name__ == "__main__":
    import multiprocessing
    rng = np.random.default_rng(7)
    draws = [{k: float(rng.triangular(*(lambda a: (a[0], min(max(v[2], a[0]), a[1]), a[1]))(sorted((v[1], v[3]))))) for k, v in RANGE.items()} for _ in range(400)]
    todo = [v for _, v in ROWS] + draws
    with multiprocessing.Pool(int(os.environ.get("PROCS", 6))) as p:
        flat = p.map(one, [(n, v) for n in JOBS for v in todo], chunksize=10)
    all_ = {n: flat[i * len(todo):(i + 1) * len(todo)] for i, n in enumerate(JOBS)}
    print("28 A in the coil without end. ! is past the limit. Board: C to spare at its tightest spot\n")
    print(f"  {'':62s} | coil 130 | board 0 | copper 105 | transistors 125")
    for r, (name, _) in enumerate(ROWS):
        print(f"  {name:62s} | " + " | ".join(f"{all_[n][r]:6.0f} C{' ' if ok(n, all_[n][r]) else '!'}" if n != "board" else f"{all_[n][r]:6.1f}{' ' if ok(n, all_[n][r]) else '!'} " for n in JOBS))
    got = {n: np.array(all_[n][len(ROWS):]) for n in JOBS}
    good = {n: np.array([ok(n, x) for x in g]) for n, g in got.items()}
    print("\n400 draws between good and bad, most often near the design's value:")
    for n in JOBS:
        g = np.sort(got[n]) if n != "board" else np.sort(got[n])[::-1]
        print(f"  {n:12s} within its limit in {100 * good[n].mean():3.0f} %; middle {np.median(g):.4g}, worst twentieth {g[380]:.4g}")
    print(f"  all four     {100 * np.mean(np.logical_and.reduce(list(good.values()))):3.0f} %")
