"""How R and L of THIS coil change with pan temperature, gap, size, current and frequency. Field model copied from
output/temper-coil-r1/model (axisymmetric, 3D bar factors, saturating permeability). Run: OMP_NUM_THREADS=1 python3 sweep.py -> em.json
Resistivity slopes: G (handbook-like); permeability slope with temperature: separate columns, because published sources disagree."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import coil_geometry as G, coil_model as CM, materials as M
KL, KR = 0.949, 0.886
W = G.with_spare(G.R1)                                    # 14.47 + 7.46 turns, the coil of record
CL = {"clad 430": ("triply", 1.2e-3, 1.45, (100., 200., 400.)), "cast iron": ("cast_iron", 1.5e-3, 1.30, (60., 100., 250.)),
      "carbon steel": ("carbon_steel", 5e-3, 1.90, (100., 200., 500.))}
OTHER = {"Al3003": 3.8e-3, "SS304": 0.9e-3}
def one(a):
    name, mu, tag, kw = a
    cls, al, Js, _ = CL[name]
    d = dict(T=25., gap=0., rad=110., I=17.5, f=45e3, mu_s=1., Js_s=1.); d.update(kw)
    G.PAN_Z0 = 110.0 + d["gap"]
    p = M.pan(cls, radius_mm=d["rad"]); dT = d["T"] - 25
    src = M.PAN_CLASSES[cls]["layers"]; lay = []
    for (t, s, m, _), (_, mat, _) in zip(p["layers"], src):
        if m > 1: lay.append((t, s / (1 + al * dT), mu * d["mu_s"], M.frohlich(mu * d["mu_s"], Js * d["Js_s"])))
        else: lay.append((t, s / (1 + OTHER[mat] * dT), m, None))
    p["layers"] = lay
    m = CM.build(W, enclosure=False, pan=p, refine=1.4)
    r = m.solve(d["f"], current=d["I"] * 2 ** .5, nl_iter=25, nl_tol=0.002, relax=0.7)
    return dict(pan=name, mu=mu, tag=tag, **d, L=r["L"] * 1e6 * KL, R=r["R"] * KR, res=m.nl_change)
V = {"base": {}, "T125": dict(T=125.), "T225": dict(T=225.), "mu+20%": dict(mu_s=1.2), "Js-4%": dict(Js_s=.96), "gap.25": dict(gap=.25),
     "gap.5": dict(gap=.5), "gap1": dict(gap=1.), "rad100": dict(rad=100.), "rad90": dict(rad=90.), "rad80": dict(rad=80.), "rad120": dict(rad=120.),
     "I5": dict(I=5.), "I10": dict(I=10.), "I28": dict(I=28.), "f38": dict(f=38e3), "f55": dict(f=55e3), "I5 T225": dict(I=5., T=225.), "I5 mu+20%": dict(I=5., mu_s=1.2), "I5 Js-4%": dict(I=5., Js_s=.96)}
if __name__ == "__main__":
    jobs = [(n, mu, t, kw) for n, c in CL.items() for mu in c[3] for t, kw in V.items()]
    with ProcessPoolExecutor(3) as ex: rows = list(ex.map(one, jobs))
    json.dump(rows, open("em.json", "w"), indent=0)
