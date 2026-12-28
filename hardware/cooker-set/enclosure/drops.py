#!/usr/bin/env python3
"""How many drops get through the vanes before the right fan. ~/.local/share/temper/cadenv/bin/python drops.py > drops.txt (about 30 s; spill.py reads the last lines)
Method of the outside review of 2026-12-27: water drops hang all round before the grille, already falling at their own steady speed. The fan's suction (sources and sinks evenly over the opening, table under the box mirrored) draws them to the wall;
each that arrives goes on between two vanes, where the air runs along them. Whatever touches a vane or a slat is caught. Drag with Schiller and Naumann's correction. Left out: turbulence, eddies behind the vanes' edges, splashing, drops torn off the film again.
So it compares shapes and is no promise: the sample print is sprayed before the wall is ordered (README.md, order of work)."""
import json, math, os
import numpy as np
from scipy.interpolate import RegularGridInterpolator
import air
F = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cut/frame.json")))
V, (_, _, A0, A1, Z0, Z1) = F["VANES"], F["GRILLES"]["front grille (right fan in)"]
G, TILT, WALL, TABLE = 9.81, math.radians(20), F["WALL"], -F["BASE"] - F["FEET"]
Q = sum(air.right_fan(F["AIR"])[1].values())
WIDE, LOW = V["out"][1] - V["out"][0], V["dam"][0]                 # the opening between the vanes, above their dam
HIGH, MID = Z1 - LOW, (Z1 + LOW) / 2
rng = np.random.default_rng(1)
gx, gy, gz = np.r_[np.linspace(-130, -20, 23), np.linspace(-18, 0, 13)], np.linspace(-180, 180, 61), np.linspace(TABLE - 1, 260, 55)


def field():
    """Air speed before the grille: x into the box, 0 at the wall's face; y along it, 0 at the fan's middle; z up."""
    p = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1); u = np.zeros_like(p)
    n, m = int(WIDE / 4), int(HIGH / 4)
    for y in (np.arange(n) + 0.5) / n * WIDE - WIDE / 2:
        for z0 in (np.arange(m) + 0.5) / m * HIGH - HIGH / 2 + MID:
            for z in (z0, 2 * TABLE - z0):
                d = (np.array([0, y, z]) - p) * 1e-3
                u += Q / (n * m) / (2 * math.pi) * d / np.maximum((d ** 2).sum(-1), 9e-6)[..., None] ** 1.5
    return RegularGridInterpolator((gx, gy, gz), u, bounds_error=False, fill_value=0.0)


AIR = field()


def lag(d, v):
    """Seconds a drop of d m takes to follow the air."""
    return 1000 * d * d / (18 * air.MU) / (1 + 0.15 * (air.RHO * v * d / air.MU) ** 0.687)


def step(v, u, d, dt):
    t = lag(d, np.linalg.norm(u - v, axis=1))[:, None]; end = u + np.array([0, 0, -G]) * t
    return end + (v - end) * np.exp(-dt / t)


def arrive(d, n=6000):
    p = np.c_[-rng.uniform(5, 120, n), rng.uniform(-150, 150, n), rng.uniform(TABLE, 250, n)]; v = np.zeros_like(p)
    for _ in range(30):
        v[:, 2] = -lag(d, abs(v[:, 2])) * G
    live, at, speed = np.ones(n, bool), [], []
    for _ in range(4000):
        i = np.flatnonzero(live)
        if not len(i):
            break
        w = step(v[i], AIR(p[i]), d, 4e-4); q = p[i] + (v[i] + w) * 0.2; hit = q[:, 0] >= -2
        ok = hit & (abs(q[:, 1]) < WIDE / 2) & (abs(q[:, 2] - MID) < HIGH / 2)
        at += list(q[ok]); speed += list(w[ok]); p[i], v[i] = q, w; live[i[hit | (q[:, 2] < TABLE)]] = False
    return np.array(at), np.array(speed)


def through(d, p, v, lean):
    """Share that touches nothing. lean 1: each half away from the fan's middle, as drawn; -1: toward it; 0: louvres only, as before 2026-12-27."""
    n = len(p); turn, depth = (math.tan(math.radians(V["turn"])), V["deep"]) if lean else (0.0, WALL)
    wy, wz = (WIDE / V["n"] - V["thick"] / math.cos(math.radians(V["turn"])), V["ties"][0] - V["ties"][1] / math.cos(TILT)) if lean else (44.8, 3.19)
    u = np.array([1, turn, math.tan(TILT)]) * (Q / (F["AIR"]["A_IN"] / 0.95 / math.cos(math.radians(V["turn"]))) if lean else Q / 49.3e-4)
    s = lean * np.sign(p[:, 1]) if lean else 1.0
    x, y, z, w, ok = np.zeros(n), rng.uniform(0, wy, n), rng.uniform(0, wz, n), np.c_[v[:, 0], v[:, 1] * s, v[:, 2]], np.ones(n, bool)
    for _ in range(4000):
        i = np.flatnonzero(ok & (x < depth))
        if not len(i):
            break
        new = step(w[i], u, d, 2e-5); m = (w[i] + new) * 1e-2; w[i] = new
        x[i] += m[:, 0]; y[i] += m[:, 1] - turn * m[:, 0]; z[i] += m[:, 2] - math.tan(TILT) * m[:, 0]
        ok[i[(y[i] < 0) | (y[i] > wy) | ((x[i] < WALL) & ((z[i] < 0) | (z[i] > wz)))]] = False
    return 100 * ok.mean()


def sprayed(d, speed, way, lean, n=6000):
    """The same for drops that a sprayer throws at the grille: straight on, or at 45 degrees from the left, the right or above."""
    p, c = np.c_[np.zeros(n), rng.uniform(-WIDE / 2, WIDE / 2, n), np.full(n, MID)], speed * math.sqrt(0.5)
    return through(d, p, np.tile({"front": (speed, 0, 0), "left": (c, c, 0), "right": (c, -c, 0), "above": (c, 0, -c)}[way], (n, 1)).astype(float), lean)


if __name__ == "__main__":
    print(f"Of the drops that reach the opening before the right fan, the share that touches nothing in it, %. {1e3 * Q:.1f} l/s drawn in, vanes turned {V['turn']:.0f} degrees. A sum, nothing here is measured")
    print(" um | vanes as drawn | leaning the other way | louvres, before")
    kept = {}
    for d in (20, 30, 50, 75, 100, 150, 300):
        p, v = arrive(d * 1e-6); a, b, c = (through(d * 1e-6, p, v, k) for k in (1, -1, 0)); kept[d] = a, b
        print(f"{d:3d} | {a:14.0f} | {b:21.0f} | {c:15.0f}")
    print("Thrown at the grille by a sprayer, for the test of the printed samples (README.md, order of work): vanes / louvres")
    print(" um, m/s | straight on | from the left | from the right | from above")
    most = {"front": 0, "side": 0, "above": 0}
    for d in (30, 50, 100, 200, 300):
        for s in (3, 6):
            o = {w: (sprayed(d * 1e-6, s, w, 1), sprayed(d * 1e-6, s, w, 0)) for w in ("front", "left", "right", "above")}
            print(f"{d:3d}, {s}   | " + " | ".join(f"{a:4.0f} / {b:4.0f}" for a, b in o.values()))
            if d >= 50:
                most = {"front": max(most["front"], o["front"][0] / o["front"][1]), "side": max(most["side"], *(o[w][0] / o[w][1] for w in ("left", "right"))), "above": max(most["above"], o["above"][0])}
    print(f"From 50 um up the vanes let through at most {most['front']:.2f} of what louvres do straight on, {most['side']:.2f} from a side; from above {most['above']:.0f} % of all. Drops the fan draws in: {kept[50][0] / through(50e-6, *arrive(50e-6), 0):.2f} at 50 um, {kept[30][0] / through(30e-6, *arrive(30e-6), 0):.2f} at 30")
    for d in (20, 50, 100):
        print(f"pass{d} = {kept[d][0]:.0f}")
    print(f"other50 = {kept[50][1]:.0f}")
