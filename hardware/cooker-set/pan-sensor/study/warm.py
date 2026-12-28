#!/usr/bin/env python3
"""Heat in the sensor of record: how much it reads low, how fast, what the coil adds, how hot each part gets. Cuts the solids of sensor.py and gives them to heat.py.
~/.local/share/temper/cadenv/bin/python warm.py > warm.txt (6 min)"""
import json, math, os, sys, tempfile
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
TMP = tempfile.mkdtemp(); os.makedirs(TMP + "/out"); os.environ["HEAT_CUTS"] = TMP
import numpy as np, build123d as bd, heat, sensor as S
from heat import DES, Model, PANS, contact, K

NA = 24


def cuts(s):
    out = []
    for i in range(NA):
        a = math.radians(360 / NA * (i + .5) + .37); c, n = math.cos(a), math.sin(a)
        k = (bd.Plane(origin=(0, 0, 0), x_dir=(c, n, 0), z_dir=(n, -c, 0)) * bd.Pos(20, -10) * bd.Rectangle(40, 100)) & s; tri = []
        for q in ([] if k is None else k if isinstance(k, list) else [k]):
            for f in q.faces():
                v, t = f.tessellate(.01, .1); p = np.array([(x.X * c + x.Y * n, x.Z) for x in v])
                if len(t): tri.append(p[np.array(t)])
        out.append(np.concatenate(tri) if tri else np.zeros((0, 3, 2)))
    return out


heat.K["nisilver"] = (40., 3.3e6)                                               # the crimp tubes and what they hold
MATS = dict(cap_Ti2="ti", cement_Pt100="cement", cement_Pt1000="cement", chip_Pt100="chip", chip_Pt1000="chip", leads_Pt100="silver", leads_Pt1000="nickel", joints_Pt100="nisilver", joints_Pt1000="nisilver", film_under_leads="pi", mica_bar="mica", stem_PEEK="peek",
            ring_RTV106="rtv", bead_at_rim="rtv", bead_at_glass="rtv", blanket="wool", lip_strip="rtv", head_PEEK="peek", ring_shims="pa", shell_PA12="pa", key_PA12="pa", lid_PA12="pa", spring="spring", splices="rtv")
MOVES = ("cap", "cement", "chip", "leads", "joints", "film", "mica", "stem", "bead_at_rim")
for name, p in (("S", 1.0), ("Sup", .5), ("Hand", 1.0)):
    S.PIN = .7 if name == "Hand" else .6                                       # a stem filed by hand: pin 1.4 thick instead of 1.2
    q = S.parts(p); np.savez_compressed(f"{TMP}/out/cut_{name}.npz", **{f"{n}|{j}": c for n in MATS for j, c in enumerate(cuts(q[n]))})
    DES[name] = dict(proud=1.0 - p, rc=S.FLAT, F=2.2 if p == 1 else 2.3, Ra=.4, read="chip_Pt100", floor=-30., foil=True, wires=(6, None, 4.0, -19.), lip=(14., 15.8, -.45, 0.), cut=name, parts=[(n, m, "m" if n.startswith(MOVES) else "f") for n, m in MATS.items()])

COLD = dict(T_up=50., T_low=40., h_up=25., h_low=25.); WET = dict(wool=(.05, .15e6)); POOR = dict(wool=(.05, .15e6), cement=(1.1, 2.4e6))
mods = {}
def mod(d, **k):
    key = d + json.dumps(k, sort_keys=True)
    if key not in mods: mods[key] = Model(d, **k)
    return mods[key]


m = mod("S"); lo = lambda pan="rough", kw={}, **c: 250 - m.read(m.steady(contact("S", pan, **c), **kw)); e = m.steady(contact("S", "clad"), T_up=250., T_low=250.)
print(f"check, everything at 250: reads off by {abs(m.read(e) - 250):.1e} K"); assert abs(m.read(e) - 250) < 1e-6
f = Model("S", n=2.); a, b = lo(), 250 - f.read(f.steady(contact("S", "rough"))); print(f"check, rough iron: grid {a:.2f}, twice as fine {b:.2f} K low"); assert abs(a - b) < .12
vol = {n: float((m.occ[n] * m.vol).sum() * 1e9) for n in ("cap_Ti2", "chip_Pt100", "stem_PEEK", "ring_RTV106")}; q0 = S.parts(1.0)
print("check, volumes in the grid against the solids, mm3: " + ", ".join(f"{n} {v:.2f}/{q0[n].volume:.2f}" for n, v in vol.items())); assert abs(vol["cap_Ti2"] / q0["cap_Ti2"].volume - 1) < .1 and abs(vol["chip_Pt100"] / q0["chip_Pt100"].volume - 1) < .15
print("\nReads low by, K, pan 250 C / 63 % of a step 25 to 200 C, s"); P = list(PANS); J = {}
print(" " * 34 + "".join(f"{p:>14s}" for p in P) + "   spread")
for tag, d, ti, bow, kw, mk in (("flat pan, 0.5 mrad", "S", .0005, 5e-6, {}, {}), ("2 mrad", "S", .002, 5e-6, {}, {}), ("bad luck: cold draught, wet wool", "S", .002, 8e-6, COLD, dict(mat=WET)), ("  the same, pan 0.5 up", "Sup", .002, 8e-6, COLD, dict(up=.5, mat=WET)), ("badly made: 5 mrad, half cement", "S", .005, 20e-6, dict(COLD, crack=5e-6), dict(mat=POOR)), ("a whole degree left", "S", .0175, 5e-6, {}, {}), ("stem filed by hand, pin 1.4 thick", "Hand", .002, 5e-6, {}, {})):
    q = mod(d, **mk); l, t = [], []
    for p in P: l.append(250 - q.read(q.steady(contact(d, p, ti, bow), **kw))); t.append(q.step(contact(d, p, ti, bow, T=140.), **{k: v for k, v in kw.items() if k == "crack"}))
    J[tag] = (l, t); print(f"{tag:34s}" + "".join(f"{x:7.2f} /{y:5.2f}" for x, y in zip(l, t)) + f"  {max(l) - min(l):.2f}")
mid = (max(J["flat pan, 0.5 mrad"][0]) + min(J["flat pan, 0.5 mrad"][0])) / 2
print(f"\nfixed correction, the middle of the first line: {mid:.2f} K at 250 with 80 round the sensor, in proportion to (pan - surroundings). Left after it, K: " + "; ".join(f"{k.strip()} {min(l) - mid:+.2f} to {max(l) - mid:+.2f}" for k, (l, t) in J.items()))

FJ = json.load(open(os.path.join(HERE, "field.json"))); worst = max(v[1] for k, v in FJ.items() if k.startswith(("cast", "ss", "tri", "carb")))
print("\nCoil's heat, 28 A, worst pan of field.txt: the reading rises by, K")
for p in ("rough", "clad"):
    h = contact("S", p); base = m.read(m.steady(h)); d = lambda q: m.read(m.steady(h, q=q)) - base
    c, le, no = d({"cap_Ti2": worst * .69e-3}), d({"leads_Pt1000": 1.9e-3, "leads_Pt100": .1e-3}), d({"leads_Pt1000": 9.3e-3}); J["eddy " + p] = (c, le)
    print(f"  {p}: cap {worst * .69:.0f} mW (at 230 C) {c:+.2f}; leads as drawn, flat, 2 mW {le:+.2f}; sum {c + le:+.2f}.   Fault, the Pt1000's leads 2.0 long standing up, 9 mW: {no:+.2f}")
print("\nFaults put in, rough iron: low / s (without: %.2f / %.2f)" % (J["flat pan, 0.5 mrad"][0][4], J["flat pan, 0.5 mrad"][1][4]))
for n, mk, kw, ck in (("10 um of air in the cement", {}, dict(crack=10e-6), {}), ("copper wires in place of constantan", dict(wire_k=380.), {}, {}), ("wires twice as thick", dict(wire_d=.16), {}, {}), ("burnt oil 0.2 thick on the cap", {}, {}, dict(film=200e-6)), ("half the force", {}, {}, dict(F=1.1)), ("blanket soaked", dict(mat=dict(wool=(.12, 1e6))), {}, {})):
    q = mod("S", **mk); l = 250 - q.read(q.steady(contact("S", "rough", **ck), **kw)); t = q.step(contact("S", "rough", T=140., **ck), **kw); J[n] = (l, t); print(f"  {n:38s} {l:.2f} / {t:.2f}")
assert J["10 um of air in the cement"][1] > J["flat pan, 0.5 mrad"][1][4] * 1.2 and J["copper wires in place of constantan"][0] > J["flat pan, 0.5 mrad"][0][4] * 1.5, "faults not seen"
print("\nHottest / mean of each part, C, clad pan at 260 and 300, 130 round the holder and 60 under it")
for Tp in (260., 300.):
    F = m.field(m.steady(contact("S", "clad", T=Tp), Tp, 130., 60.)); hot = {n: (np.nanmax(F[o > .3]) if (o > .3).any() else np.nanmax(F[o > .02]), float(np.nansum(np.where(np.isnan(F), 0, F) * o * m.vol) / (o * m.vol)[~np.isnan(F)].sum())) for n, o in m.occ.items() if (o > .02).any()}; J[f"hot {Tp:.0f}"] = hot
    print(f"  {Tp:.0f}: " + ", ".join(f"{n} {x:.0f}/{y:.0f}" for n, (x, y) in hot.items()))
def ear(Tg, Tair, Th, k, d=1.6e-3, w=3.6e-3):
    """the head's ear under the rim bead, a rod in 60 slices: warmed by the glass through the bead's rubber pillow, air and radiation; joined to the head's ring below -4; air on its other sides. Its top, C"""
    n = 60; L = 6.25e-3; dx = L / n; A = w * w; M = np.zeros((n, n)); b = np.zeros(n)
    for i in range(n):
        for j in (i - 1, i + 1):
            g = k * (A - (math.pi * .9e-3 ** 2 if min(i, j) * dx < 2.25e-3 else 0)) / dx        # the pocket under the bead takes its middle away
            if 0 <= j < n: M[i, i] += g; M[i, j] -= g
        s = 10. * 3 * w * dx; M[i, i] += s; b[i] += s * Tair
        if i * dx > .85e-3: s = k * w * dx / d; M[i, i] += s; b[i] += s * Th
    s = .21 * math.pi * (1.5e-3 ** 2 - .9e-3 ** 2) / 2.65e-3 + (A - math.pi * 1.5e-3 ** 2) * (.038 / 3.15e-3 + 4 * 5.67e-8 * .8 * 480. ** 3); M[0, 0] += s; b[0] += s * Tg
    return float(np.linalg.solve(M, b)[0])
print("\nThe rim bead's ear, own sum (the heat model is round and cannot hold it): its top, C, glass 1 under the pan, air 130 / 80")
for Tp in (260., 300.):
    e = [ear(Tp - 1, Ta, J[f"hot {Tp:.0f}"]["head_PEEK"][0], .27) for Ta in (130., 80.)]; J[f"ear {Tp:.0f}"] = e; print(f"  {Tp:.0f}: {e[0]:.0f} / {e[1]:.0f}. PEEK melts at 343. The shell's nylon melts at 187: the post stood on it before")

print("\nThe bench test: on a heated block at 250, room 25 all round, read when steady. Low by, K, smooth block / rough iron block")
room = dict(T_up=25., T_low=25.); BE = {}
for n, mk, kw, ck in (("good sensor", {}, {}, {}), ("good, 2 mrad out, 1.6 N", {}, {}, dict(tilt=.002, F=1.6)), ("cement cracked, 10 um of air", {}, dict(crack=10e-6), {}), ("  30 um", {}, dict(crack=30e-6), {}), ("  50 um", {}, dict(crack=50e-6), {}), ("  100 um", {}, dict(crack=100e-6), {}), ("copper wires in place of constantan", dict(wire_k=380.), {}, {}), ("wax or oil 0.1 on the cap", {}, {}, dict(film=100e-6)), ("blanket left out", dict(drop=("blanket",)), {}, {})):
    q = Model("S", **mk); v = [250 - q.read(q.steady(contact("S", p, **ck), **room, **kw)) for p in ("clad", "rough")]; BE[n] = v; print(f"  {n:38s}{v[0]:6.2f} /{v[1]:5.2f}")
J["bench"] = BE
h = contact("S", "clad"); m.steady(h, 250., 25., 25.); M_, b_, bu_, c_ = m.build(h, 250., 25., 25., Tf=150.); lu = heat.splu((heat.sp.diags(c_ / 2.) + M_).tocsc()); T = np.full(m.n, 25.); w = m.w("chip_Pt100"); y = []
for i in range(2700): T = lu.solve(c_ / 2. * T + b_ + bu_); y.append(250 - float(w @ T))
print("  a cold sensor set down on the smooth block reads low by, K: " + ", ".join(f"{y[int(t / 2) - 1]:.2f} after {t:.0f} s" for t in (10, 20, 40, 300, 900, 1800, 5400)))
B = heat.DES["B"]; J["DES"] = None; json.dump(J, open(os.path.join(HERE, "warm.json"), "w"), indent=1, default=float)
