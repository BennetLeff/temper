"""Zero heat flux head under solid glass, plate model: error and lag. python3 zhf.py"""
import sys, os, numpy as np; sys.path.insert(0, "thermal"); from plant import *
PAN = {"clad": (.11, 2.8e-3, 129, 3.03e6, .08, 2e-3, .15), "iron": (.11, 5e-3, 50, 3.31e6, .05, 4e-3, .8)}
def go(pans, cases, T, p, base, step=None):
    P = Plants(len(cases)); 
    for i, (pan, gap, rg, h, c, err, ind) in enumerate(cases): P.init(i, 0, PAN[pan], [.87, 1800, 0, .5, gap, 0, 1000, 14, 7, 1.5e-3, 45, 0, 25, 1, 300], 3); P.zhf(i, rg, h, c, 3., err, ind)
    integ = np.zeros(len(cases)); prev = P.read()[:, MID].copy(); out = []
    for t in range(T):
        m = P.o[:, MID].copy(); s = np.where(t < base, p, step or p); e = s - m - 12 * (m - prev); prev = m; integ = np.clip(integ + np.where(abs(e) < 8, .15 * e, 0), 0, 600); P.run(np.where(e > -.5, np.clip((60 * e + integ) / 18, 0, 100), 0.)); out.append(P.o.copy())
    return np.array(out)
base = (15, 3000., 6., 0., 0.); var = [("as drawn, 15 mm", base), ("10 mm", (10,) + base[1:]), ("poor contact 800 W/m2K", (15, 800., 6., 0., 0.)), ("guard 0.3 K out", (15, 3000., 6., .3, 0.)), ("guard 1 K out", (15, 3000., 6., 1., 0.)), ("0.3 W from the coil in the head", (15, 3000., 6., 0., .3)), ("2 W from the coil in the head", (15, 3000., 6., 0., 2.))]
print("steady error against the pan's middle, K, at 80 / 100 / 200 / 250 C; then lag: time to 63 % of a step from 150 to 200 C, s, and largest error while heating to 200 C")
for pan in PAN:
    for gap in (0., .1, .3, .5, 1.):
        for nm, v in var:
            if gap not in (0., .1, .5) and v != base: continue
            cs = [(pan, gap) + v]; r = [go(PAN, cs, 2400, t, 9999)[-1, 0] for t in (80, 100, 200, 250)]; st = go(PAN, cs, 2700, 150, 1800, 200)[:, 0]; a, b = st[1799, ZTS], st[-1, ZTS]; u = lambda k, a, b: np.argmax(st[1800:, k] > a + .63 * (b - a)); w = go(PAN, cs, 900, 200, 9999)[:, 0]
            print(f"  {pan:5s} gap {gap:.1f} mm  {nm:32s} " + " / ".join(f"{x[ZTS]-x[MID]:+5.1f}" for x in r) + f" | flat sensor {r[2][FLAT]-r[2][MID]:+5.1f} at 200 | lag {u(ZTS,a,b)-u(MID,st[1799,MID],st[-1,MID]):4.0f} s (flat sensor there {u(FLAT,st[1799,FLAT],st[-1,FLAT])-u(MID,st[1799,MID],st[-1,MID]):4.0f}) | heating {np.min(w[:,ZTS]-w[:,MID]):+5.0f} | guard {r[2][ZPW]:.1f} W", flush=True)
