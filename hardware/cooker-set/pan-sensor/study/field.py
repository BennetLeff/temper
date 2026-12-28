#!/usr/bin/env python3
"""Heat from the coil's field in the sensor of record, by the coil study's own solver (axisymmetric, metal meshed in): the cap with its rim rolled down, flat, and with faults. ~/.local/share/temper/cadenv/bin/python field.py > field.txt (4 min)
Runs from this folder alone: coilmodel/ holds that solver's four files, unchanged, from git branch study/coil-r1 (b4bc0edbb), output/temper-coil-r1/model.
28 A rms, 60 kHz. Peak fields. Resistivity cold: the worst; at 230 C titanium makes 0.69 of it."""
import json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "coilmodel"), os.path.join(HERE, "..")]
import numpy as np
import coil_geometry as G, coil_model as CM, materials as M, sensor as S
W, grid, I, GAP = G.with_spare(G.R1), CM.make_grid, 28 * math.sqrt(2), 21            # as in ../../enclosure/stack_field.py: coil R1 with its spare turns; GAP mm from the ferrite's underside to the earthed sheet
RAD, top, ZT = 175, 93 - GAP, 110.0                       # glass top in the study's frame
TI = 1.79e6; EX = {"r": [], "z": []}


def mg(lo, hi, reg, hmax, growth, mandatory=()):
    reg, m = list(reg), list(mandatory)
    if lo < 0:
        reg += [((top - 1.5) / 1e3, top / 1e3, .12e-3), (top / 1e3, .1, 1e-3), (.0988, .1002, .2e-3), ((top - 60) / 1e3, (top - 1.5) / 1e3, 2e-3)] + EX["z"]
        m += [(top - 1.5) / 1e3, top / 1e3, .1] + [x for a, b, _ in EX["z"] for x in (a, b)]
    else:
        reg += [((RAD - 3) / 1e3, (RAD + 1) / 1e3, .4e-3), (.150, .26, 1.5e-3), (0, .025, .5e-3)] + EX["r"]
        m += [RAD / 1e3] + [x for a, b, _ in EX["r"] for x in (a, b)]
    g = grid(lo, hi, [(round(a, 7), round(b, 7), h) for a, b, h in reg], hmax, growth, mandatory=sorted(set(round(x, 7) for x in m)))
    assert np.diff(g).min() > 3e-6, "two grid lines on top of each other: the field would come out wrong"
    return g


CM.make_grid = mg


def solve(f, pan, gap, parts):
    EX["r"] = [(0, .0045, .1e-3)]; zz = sorted({round(x, 3) for p in parts for x in p[3:5]})
    EX["z"] = [(round(a / 1e3, 7), round(b / 1e3, 7), max((b - a) / 3, .02) / 1e3) for a, b in zip(zz, zz[1:])]
    p = None; G.PAN_Z0 = ZT + gap
    if pan: p = M.pan(pan[0], radius_mm=pan[1]); p["f_grid"] = f
    m = CM.build(W, pan=p); m.add_conductor("sheet", 0, RAD / 1e3, (top - 1.5) / 1e3, top / 1e3, M.SIGMA["Al5052"])
    for n, r0, r1, z0, z1, s in parts: m.add_conductor(n, r0 / 1e3, r1 / 1e3, z0 / 1e3, z1 / 1e3, s)
    r = m.solve(f); return m, sum(r["losses"][n] for n, *_ in parts) * I * I


def cap(z, roll=.3, s=TI, t=.127, n=5):
    """the rim as steps of a stair, each joined to the next"""
    q, w = [("mid", 0, S.FLAT if roll else S.RC, z - t, z, s)], S.RC - S.FLAT
    for i in range(n if roll else 0):
        a, b = S.FLAT + w * i / n, S.FLAT + w * (i + 1) / n; d0, d1 = roll * i / n, roll * (i + 1) / n
        q.append((f"rim{i}", a, b, z - t - d1, z - d0, s * t / (t + d1 - d0)))          # same metal per area
    return q


wB = lambda B, f=60e3: 2 * math.pi * f * B
disc = lambda B, R=4.5e-3, s=TI, t=1.27e-4, f=60e3: math.pi * s * t * wB(B, f) ** 2 * R ** 4 / 16
out = {}
m, a = solve(60e3, None, 0, cap(ZT + 1, 0)); m0, _ = solve(60e3, None, 0, [("x", 0, 4.5, ZT + .873, ZT + 1, 1.0)])
B = float(abs(m0.B_at(np.array([.002]), np.array([(ZT + 1) / 1e3]))[1][0])) * I
print(f"check, flat cap 9 across, no pan: meshed {1e3 * a:.0f} mW, thin-disc formula at the bare field {1e3 * B:.2f} mT: {1e3 * disc(B):.0f} mW, {100 * (a / disc(B) - 1):+.1f} %"); assert abs(a / disc(B) - 1) < .06
_, twice = solve(60e3, None, 0, cap(ZT + 1, 0, 2 * TI)); print(f"planted fault, metal conducts twice as well: {twice / a:.2f} times the heat: {'found' if twice / a > 1.5 else 'NOT found'}"); assert twice / a > 1.5
ghost, _ = solve(60e3, None, 0, cap(ZT + 1, .3, 1.0)); B2 = float(abs(ghost.B_at(np.array([.002]), np.array([(ZT + 1) / 1e3]))[1][0])) * I
print(f"check, the rolled rim's grid with metal that does not conduct: {1e3 * B2:.2f} mT, must equal {1e3 * B:.2f}"); assert abs(B2 / B - 1) < .01
print(f"{'mW, cold metal':44s}{'flat cap':>10s}{'rolled rim':>12s}")
rows = {"no pan, cap 1.0 up": (None, 0, 1.0)}
for c, r in (("cast_iron", 110), ("ss430", 60), ("ss430", 110), ("triply", 110), ("carbon_steel", 60)):
    rows[f"{c} radius {r}"] = ((c, r), .02, 0.0)
rows["ss430 radius 60, middle 0.5 up"] = (("ss430", 60), .52, .5)
for n, (pan, gap, up) in rows.items():
    a, b = (1e3 * solve(60e3, pan, gap, cap(ZT + up, k))[1] for k in (0, .3)); out[n] = (a, b); print(f"{n:44s}{a:10.1f}{b:12.1f}")
_, w = solve(60e3, None, 0, cap(ZT + 1) + [("wall", 4.373, 4.5, ZT + 1 - .3 - .127 - 5, ZT + 1 - .3 - .127, TI)]); print(f"if the rim were drawn down 5 mm into a wall: {1e3 * w:.0f} mW with no pan: the rim must stay a rim"); out["wall5"] = 1e3 * w
json.dump(out, open(os.path.join(HERE, "field.json"), "w"), indent=1)
