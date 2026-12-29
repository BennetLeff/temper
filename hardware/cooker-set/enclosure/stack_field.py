#!/usr/bin/env python3
"""Coil over an earthed aluminium sheet, with the coil study's own field solver (git branch study/coil-r1). About 20 s.
Run: ~/.local/share/temper/cadenv/bin/python stack_field.py > stack_field.txt
The solver is round: a sheet of radius 175, and one of 146 (its shortest reach), stand for the shield, and a full ring of metal from the sheet to 7 above the ferrite's underside
stands for the heatsink, which really covers about a seventh of the circle. Its 2D numbers carry the study's 3D correction factors."""
import io, json, math, os, subprocess, sys, tarfile, tempfile
from concurrent.futures import ProcessPoolExecutor
T = os.environ.get("STACK_T") or tempfile.mkdtemp()
if "STACK_T" not in os.environ:
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    tar = subprocess.run(["git", "archive", "study/coil-r1", "output/temper-coil-r1/model"], cwd=top, capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(T, filter="data")
    os.environ["STACK_T"] = T
sys.path.insert(0, T + "/output/temper-coil-r1/model")
import numpy as np
import coil_geometry as G, coil_model as CM, materials as M, litz
K = json.load(open(T + "/output/temper-coil-r1/model/results/compare_3d.json"))["factors"]
W, grid, I = G.with_spare(G.R1), CM.make_grid, 28 * math.sqrt(2)
RING, GAP, SMALL = 145, 21, 146                   # mm; GAP from the ferrite's underside (z 93 in the study) to the sheet


def case(a):
    gap, ring, pan, f, RAD = a
    bare, gap = gap >= 200, GAP if gap >= 200 else gap
    top = 93 - gap

    def mg(lo, hi, reg, hmax, growth, mandatory=()):
        reg, m = list(reg), list(mandatory)
        if lo < 0:
            reg += [((top - 1.5) / 1e3, top / 1e3, .12e-3), (top / 1e3, .1, 1e-3), (.0988, .1002, .2e-3), ((top - 60) / 1e3, (top - 1.5) / 1e3, 2e-3)]
            m += [(top - 1.5) / 1e3, top / 1e3, .1]
        else:
            reg += [((RAD - 3) / 1e3, (RAD + 1) / 1e3, .4e-3), (.150, .26, 1.5e-3)] + ([(ring / 1e3, ring / 1e3 + .0015, .15e-3)] if ring else [])
            m += [RAD / 1e3] + ([ring / 1e3] if ring else [])
        return grid(lo, hi, reg, hmax, growth, mandatory=m)
    CM.make_grid = mg
    p = None
    if pan:
        p = M.pan("cast_iron", radius_mm=110, mu=100.); p["f_grid"] = f
    m = CM.build(W, pan=p)
    if not bare:                                 # 200 or more: no sheet at all, for the field through the opening
        m.add_conductor("sheet", 0, RAD / 1e3, (top - 1.5) / 1e3, top / 1e3, M.SIGMA["Al5052"])
    if ring:
        m.add_conductor("ring", ring / 1e3, RAD / 1e3, top / 1e3, .1, M.SIGMA["Al5052"])
    r = m.solve(f)
    ac = litz.winding_rac(m, f, 100.0); dc = 1e3 * (ac["R_dc_ohm"] - litz.R_TERM) / ac["length_m"] * 2e-3 * math.pi       # copper's heat by turn: mohm of each, field losses and plain resistance
    part = [(t["r_mm"], dc * t["r_mm"] * t["weight"] + t["R_prox_mohm"]) for t in ac["per_turn"]]
    inner = sum(w for q, w in part if q < 88) / sum(w for _, w in part)

    def b(rr, z):
        rr = np.asarray(rr, float)
        x, y = m.B_at(rr / 1e3, np.full_like(rr, z / 1e3)); return np.hypot(abs(x), abs(y)) * I * 1e3
    board = float(b(np.linspace(5, RAD - 30, 60), top - 1.5 - 10).max())
    edge = float(b([RAD - 5], top - 1.5 - 10)[0])
    knob = float(b([200], 97)[0])
    rr = np.linspace(141, 152, 23)                                        # where the earthed strip in the rear outlet lies, 1.6 above the ferrite's underside: the field square to it
    strip = float(abs(m.B_at(rr / 1e3, np.full_like(rr, .0946))[1]).max()) * I
    return a, r["L"] * 1e6 * K["k_L_pan" if pan else "k_free"], r["losses"].get("sheet", 0) * I * I, r["losses"].get("ring", 0) * I * I, board, knob, edge, strip * 1e3, inner


if __name__ == "__main__":
    jobs = [(g, 0, p, 40e3, 175) for g in (10, 15, GAP, 30) for p in (0, 1)] + [(GAP, RING, p, 40e3, 175) for p in (0, 1)] + [(GAP, 0, 1, 35e3, 175), (GAP, 0, 1, 60e3, 175)] + [(GAP, 0, p, 40e3, SMALL) for p in (0, 1)] + [(200, 0, 0, 40e3, 175)]
    with ProcessPoolExecutor(4) as ex:
        R = {x[0]: x[1:] for x in ex.map(case, jobs)}
    print("Coil in 28 A rms. sheet gap mm, metal ring at mm (0 none), pan, kHz, sheet radius | coil uH | sheet W | ring W, whole circle | peak mT 10 mm under the sheet, 30 or more inside its edge | at r 200, panel height | 10 under the sheet, 5 inside its edge")
    for a, v in R.items():
        print(f"{a[0]:3d} {a[1]:4d} {'cast iron 220' if a[2] else 'no pan       '} {a[3] / 1e3:.0f} {a[4]} | {v[0]:5.1f} | {v[1]:5.1f} | {v[2]:5.1f} | {v[3]:.2f} | {v[4]:.2f} | {v[5]:.2f}")
    o, p, g, m = R[GAP, 0, 0, 40e3, 175], R[GAP, 0, 1, 40e3, 175], R[GAP, RING, 0, 40e3, 175], R[GAP, 0, 0, 40e3, SMALL]
    print(f"\nsheet_gap = {GAP}\nring_r = {RING}\nL_free = {o[0]:.1f}\nL_ring = {g[0]:.1f}\nW_free = {o[1]:.1f}\nW_pan = {p[1]:.1f}\nmT_board = {max(o[3], p[3], m[3]):.2f}\nmT_edge = {m[5]:.2f}\nmT_knob = {max(o[4], p[4], m[4]):.2f}\nsmall_r = {SMALL}\nL_small = {m[0]:.1f}\nW_small = {m[1]:.1f}\nmT_open = {R[200, 0, 0, 40e3, 175][3]:.2f}\nL_open = {R[200, 0, 0, 40e3, 175][0]:.1f}\nmT_strip = {max(o[6], p[6], m[6]):.2f}\ninner_heat = {max(v[7] for v in R.values()):.3f}\nouter_heat = {1 - min(v[7] for v in R.values()):.3f}")
