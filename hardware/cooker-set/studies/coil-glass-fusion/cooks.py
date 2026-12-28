"""Random cooks: the pan, the glass and the coil's signals. The filter never sees what is drawn here. Tags: C calculated, G guess."""
import json, os, sys, numpy as np
from scipy.interpolate import CubicSpline
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "thermal"))
from plant import *
EMT = json.load(open(os.path.join(H, "em", "em.json")))
def em_tab(name, lnmu):
    """ln R and ln L of this coil: change with temperature (3 points), permeability, saturation, gap, size; between the solved permeabilities"""
    mus = sorted({r["mu"] for r in EMT if r["pan"] == name}); T = []
    for mu in mus:
        d = {r["tag"]: np.log([r["R"], r["L"]]) for r in EMT if r["pan"] == name and r["mu"] == mu}; b = d["base"]
        T.append(dict(base=b, T=np.array([0 * b, d["T125"] - b, d["T225"] - b]), mu=(d["mu+20%"] - b) / np.log(1.2), Js=(d["Js-4%"] - b) / np.log(.96),
                      gap=((.25 * (d["gap.25"] - b) + .5 * (d["gap.5"] - b) + (d["gap1"] - b)) / (.0625 + .25 + 1)), rad=np.array([d["rad80"], d["rad90"], d["rad100"], b, d["rad120"]]) - b))
    x = np.log(mus); return {k: np.array([[np.interp(lnmu, x, [np.ravel(t[k])[i] for t in T]) for i in range(np.size(T[0][k]))]]).reshape(np.shape(T[0][k])) for k in T[0]}
MAT = {"clad 430": ((100, 400), 4.1), "cast iron": (( 60, 250), 3.9), "carbon steel": ((100, 500), 2.8)}
class Coil:
    """ln R, ln L at one fixed probe frequency against pan temperature, position and time"""
    def __init__(s, rng, name, rad, gap, W=1.0):
        s.t = em_tab(name, rng.uniform(*np.log(MAT[name][0]))); s.u = rng.uniform(.8, 1.2)                    # resistivity slope +-20 % (G)
        s.bmu = rng.uniform(-.0005, .0025); s.bJ = -rng.uniform(.0002, .0004)                                 # permeability slopes per K (G; sources disagree on the sign)
        s.warp = W * rng.normal(0, .12); s.gap0 = gap; s.rad = rad * 1e3; s.d = 0.0; s.pop = 0.0; s.jit = np.zeros(2)     # base bends with heat: mm at +200 K (G)
        s.drift = np.zeros(2); s.rate = W * rng.normal(0, 1, 2) * (.005, .0015) / 3600; s.R0 = MAT[name][1]; s.cu = rng.normal(0, .15)  # electronics: 0.5 and 0.15 % an hour (G)
        s.stir = W * 10 ** rng.uniform(-4, -2.9); s.rng = rng                                                          # small movements by the cook, 0.01 to 0.13 % (G)
        s.phi = np.linspace(0, 2 * np.pi, 24, endpoint=False); s.edge = CubicSpline((80, 90, 100, 110, 120), s.t["rad"]); s.f0 = s.raw(25., 40.)
    def radial(s, d):
        return s.edge(np.clip(s.rad + d * np.cos(s.phi), 74, 126)).mean(0)
    def raw(s, Tskin, Tcoil):
        dT = Tskin - 25; x = s.u * dT; y = np.array([s.t["T"][:, j] @ (((x - 100) * (x - 200)) / 2e4, -x * (x - 200) / 1e4, x * (x - 100) / 2e4) for j in (0, 1)])
        y = y + s.t["mu"] * s.bmu * dT + s.t["Js"] * s.bJ * dT
        g = np.clip(s.gap0 + s.warp * dT / 200 + s.pop, 0, 3); y = y + g * s.t["gap"]                    # straight line: the solver's own scatter is about 1 % of R between gaps
        y = y + s.radial(s.d); y[0] += s.cu * .1 * .0039 * (Tcoil - 40) / s.R0; return y
    def read(s, Tskin, Tcoil, on):
        s.drift += s.rate; s.jit = .9 * s.jit + s.rng.normal(0, 1, 2) * s.stir * .44
        return s.raw(Tskin, Tcoil) - s.f0 + s.drift + s.jit + s.rng.normal(0, 1, 2) * ((.0005, .0003) if on else (.0016, .0008))
def draw(rng, high, model):
    kind = rng.choice(["clad", "stainless", "steel", "iron"], p=[.4, .15, .2, .25]); em = {"clad": "clad 430", "stainless": "clad 430", "steel": "carbon steel", "iron": "cast iron"}[kind]
    k, rc, th, eps = {"clad": (129, 3.03e6, rng.uniform(2e-3, 3.2e-3), .15), "stainless": (25, 3.6e6, rng.uniform(.8e-3, 1.5e-3), .25), "steel": (50, 3.69e6, rng.uniform(1.2e-3, 3e-3), .7), "iron": (50, 3.31e6, rng.uniform(3.5e-3, 7e-3), .8)}[kind]
    rad = rng.uniform(.08, .12); wall = rng.uniform(.04, .12); gap = min(rng.exponential(.15), .7); dish = float(rng.random() < .5)
    oil = water = 0.0
    if high: oil = 0.0 if rng.random() < .4 else rng.uniform(.1, 1.2)
    else: water, oil = (rng.uniform(.4, 4), 0.) if rng.random() < .85 else (0., rng.uniform(.2, 1.5))
    a = [rng.uniform(.82, .92), rng.uniform(1100, 1800), water, oil, gap, dish, 10 ** rng.uniform(2.5, 3.5), rng.uniform(8, 22), rng.uniform(4, 10), rng.uniform(.5e-3, 3e-3), rng.uniform(15, 60), 0, 25, rng.uniform(.8, 1.3), rng.uniform(200, 500)]
    c = dict(kind=kind, em=em, k=[rad, th, k, rc, wall, th * rng.uniform(.6, 1), eps], a=a, model=model, set=rng.uniform(150, 250) if high else rng.uniform(60, 95), high=high, kth=k, th=th, rad=rad, gap=gap)
    ev = []                                                                                                            # events (G)
    if rng.random() < .5: ev.append((rng.uniform(400, 2200), "slide", rng.uniform(5, 20)))
    if rng.random() < .25: ev.append((rng.uniform(400, 2200), "lift", (rng.uniform(5, 25), rng.uniform(0, 15), gap * rng.uniform(.5, 2) + rng.uniform(0, .1))))
    if rng.random() < .5: ev.append((rng.uniform(900, 2200), "food", rng.uniform(.1, .5)))
    if rng.random() < .25: ev.append((rng.uniform(300, 2200), "pop", rng.uniform(.05, .3)))
    if rng.random() < .4 and (water or oil): ev.append((rng.uniform(900, 2200), "add", rng.uniform(.1, .6)))
    c["ev"] = sorted(ev, key=lambda e: e[0]); return c
class Run:
    """N cooks side by side. step(power %) -> what the cooker can see; .o is the truth"""
    def __init__(s, seed, n, high, model=None, events=True, zhf=None, quiet=1.0):
        s.rng = [np.random.default_rng([seed, i, int(high)]) for i in range(n)]; s.n = n; s.P = Plants(n)
        s.c = [draw(s.rng[i], high, (i % 2 if model is None else model)) for i in range(n)]; s.coil = []
        for i, c in enumerate(s.c):
            if not events: c["ev"] = []
            s.P.init(i, c["model"], c["k"], c["a"], 7 + i); s.coil.append(Coil(s.rng[i], c["em"], c["rad"], c["gap"], quiet))
            if zhf and c["model"] == 0: g = s.rng[i]; s.P.zhf(i, *((g.uniform(12, 15), np.exp(g.uniform(np.log(800), np.log(5000))), g.uniform(4, 10), 3., g.normal(0, .3), g.uniform(0, .3)) if zhf == "rand" else zhf))
        s.zhf = zhf; s.o = s.P.read().copy(); s.t = 0; s.off = np.zeros(n); s.set = np.array([c["set"] for c in s.c]); s.pw = np.zeros(n)
        s.th = np.array([.87 * 1e4 / 3 * c["th"] / (c["kth"] * np.pi * c["rad"] ** 2) for c in s.c]) * 1e-4                     # skin above the mean of the base, K per W (C)
    def step(s, pct):
        for i, c in enumerate(s.c):
            for e in c["ev"]:
                if int(e[0]) == s.t:
                    if e[1] == "slide": s.coil[i].d = min(np.hypot(s.coil[i].d, e[2]), 30.); s.P.set(i, "gap", np.clip(c["gap"] * s.rng[i].uniform(.7, 1.5), 0, 1.))
                    if e[1] == "lift": s.off[i] = e[2][0]; s.coil[i].d = e[2][1]; s.coil[i].gap0 = e[2][2]; s.P.set(i, "gap", 5.)
                    if e[1] == "food": s.P.set(i, "food", e[2])
                    if e[1] == "pop": s.coil[i].pop = e[2]
                    if e[1] == "add":                                                                                            # cold liquid stirred in
                        w = s.o[i, WATER] > 0; m0 = s.o[i, WATER] if w else c["a"][3]; m = e[2]
                        s.P.set(i, "bulk", (m0 * s.o[i, BULK] + m * 15) / (m0 + m)); s.P.set(i, "water" if w else "oil", m0 + m)
        lifted = s.off > 0; pct = np.where(lifted, 0., pct); s.o = s.P.run(pct).copy(); s.t += 1
        for i in np.flatnonzero(lifted):
            s.off[i] -= 1
            if s.off[i] <= 0: s.off[i] = 0; s.P.set(i, "gap", min(s.coil[i].gap0, 1.))
        s.pw = s.o[:, PW]
        coil = np.array([s.coil[i].read(s.o[i, EM] + s.th[i] * s.pw[i], s.o[i, CAV] + 20 * s.pw[i] / 1800, s.pw[i] > 0) if not s.off[i] else (np.nan, np.nan) for i in range(s.n)])
        ts = s.o[:, ZTS] if s.zhf else s.o[:, FLAT]
        ts = ts + np.array([r.normal(0, .15) for r in s.rng])
        return dict(ts=ts, coil=coil, p=s.pw * (1 + .02 * np.sin(s.t / 97.)), lifted=lifted)
def demand(set_, T, rate, integ, stage=1800.):
    """The same plain loop for every estimate: proportional on temperature led by 12 s, slow integral"""
    e = set_ - T - 12 * np.clip(rate, -5, 5); integ += np.where(np.abs(e) < 8, .15 * e, 0); np.clip(integ, 0, 600, out=integ)
    return np.where(e > -.5, np.clip((60 * e + integ) / 18, 0, 100), 0.)
