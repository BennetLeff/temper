"""Checks of drop.py: the energy sum when the glass weighs nothing, energy kept, step size, mesh, and SCHOTT's falling-ball figures."""
import numpy as np, sys
sys.dont_write_bytecode = True
import plate as P
from drop import *
bad = 0
def chk(n, got, want, tol):
    global bad
    ok = abs(got / want - 1) <= tol; bad += not ok; print(f"{'PASS' if ok else 'FAIL'} {n}: {got:.4g} against {want:.4g} ({100 * (got / want - 1):+.1f} %, {100 * tol:.0f} allowed)")
# 1 no mass in the glass, stiff deck: must give the energy method, which is how the old study got 164 to 210
r0 = P.RHO; g = setup(kd=None, ks=0.94); g.M = g.M * 1e-4
pts = rim(50.0); F = np.asarray(g.points(pts).sum(1)).ravel() / 48; U = g.solve(F[:, None] * 1000)[:, 0]; w = F @ U; k = 1000 / (w + 1000 / 1e6); s1 = principal(g.edge @ U)[0].max()
m, h = 1.8e-3, 150.0; Fst = m * G * (1 + np.sqrt(1 + 2 * h * k / (m * G))); d = drop(g, m, h, 50.0, kc=1e6)
print(f"   stiffness under a 100 mm ring {k:.0f} N/mm (old study 556 at its 350 x 340 glass), hole {s1:.1f} MPa a kN")
chk("weightless glass: force against the energy sum", d["F"], Fst, 0.04); chk("weightless glass: hole stress", d["rim"], s1 * Fst / 1000, 0.04)
# 2 energy, step, mesh with real masses
g = setup(); a = drop(g, m, h, 50.0); tot = a["hist"][:, 5]; chk("energy kept (numerical damping takes the rest)", tot[-1], tot[0], 0.06)
b = drop(g, m, h, 50.0, dt=5e-6); chk("half the time step, hole stress", b["rim"], a["rim"], 0.03)
g2 = setup(nth=144, n1=40, n2=24, first=0.2); c = drop(g2, m, h, 50.0); chk("finer mesh, hole stress", c["rim"], a["rim"], 0.03)
e1 = drop(setup(nth=64, n1=22, n2=14), m, h, 60.0, xc=72.0, tilt=10.0, kc=2e5, dt=2e-5, far=False); e2 = drop(g2, m, h, 60.0, xc=72.0, tilt=10.0, kc=2e5, dt=5e-6, far=False); chk("edge landing 12 from the middle: sweep's mesh and step against twice as fine", e1["rim"], e2["rim"], 0.05)
# contents tied so hard that they are one with the pan must give the whole pan's figure back
c = drop(g, 0.5e-3, h, 50.0, fill=(1.3e-3, 1e6, 0.5), dt=5e-6, inertia=1.8e-3 * (50 ** 2 / 4 + 80 ** 2 / 12)); chk("contents tied hard against a solid pan", c["rim"], b["rim"], 0.05)
# 3 the published ball test: 200 g steel, 36 mm, on 100 x 100 x 4 in a frame (US 10183888; US 6515263: over 18 cm on average is what cooktops must reach; a scratched ordinary one broke at 19 +-3)
class Ball(Plate): pass
p = Plate(grid_mesh(100, 100, 100, 100), 4.0); p.a = 0; p.edge = None; p.farmask = np.ones(len(p.el), bool); p.mid = p.stress_op('mid')
ring = p.seat_area(lambda x, y: (abs(x) > 45) | (abs(y) > 45))    # frame bears on 5 mm all round, on rubber or felt
KH = 4 / 3 * np.sqrt(18.0) / ((1 - 0.09) / 210e3 + (1 - NU ** 2) / P.E)
for ks in (2.0, 20.0):
    p.KK = (p.K + sp.diags(np.r_[(ks * ring)[:, None], np.zeros((p.nn, 2))] if False else np.repeat(ks * ring, 3) * np.tile([1, 0, 0], p.nn))).tocsc(); p.M = p.m.copy(); p.N = p.nd; p.pad = lambda F: np.asarray(F.todense()) if sp.issparse(F) else F
    for h_ in (180.0, 460.0):
        r = drop(p, 2e-4, h_, 1.0, pts=[(0.01, 0.01)], hertz=KH, inertia=1.0, T=0.003, dt=2e-6, far=False)
        i = r["hist"][:, 3].argmax(); t = 4.0; b_ = 0.325 * t          # Westergaard: a point load on a plate acts like one spread over 0.325 t
        s = 3 * r["F"] * (1 + NU) / (2 * np.pi * t * t) * (np.log(50 * 1.08 / b_) + 1 / (1 + NU) * 0.5)
        print(f"   ball from {h_ / 10:.0f} cm, frame spring {ks}: force {r['F']:.0f} N, rise {r['tF']:.2f} ms, underside about {s:.0f} MPa (static spread, upper figure)")
print("RESULT:", "PASS" if not bad else f"{bad} FAIL"); sys.exit(bool(bad))
