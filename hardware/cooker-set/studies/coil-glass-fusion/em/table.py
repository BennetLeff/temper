"""em.json as readable sensitivities. python3 table.py > em.txt"""
import json, numpy as np
from scipy.interpolate import CubicSpline
E = json.load(open("em.json")); print("worst non-convergence of the saturating iteration: %.4f" % max(r["res"] for r in E))
print("Coil of record, base 220 mm on the glass, 45 kHz, 17.5 A unless said. Changes in % of R / % of L. Permeability held fixed with temperature unless said.\n")
rows = {}
for name in ("clad 430", "cast iron", "carbon steel"):
    for mu in sorted({r["mu"] for r in E if r["pan"] == name}):
        d = {r["tag"]: r for r in E if r["pan"] == name and r["mu"] == mu}; b = d["base"]; pc = lambda t, b=b: (100 * np.log(d[t]["R"] / b["R"]), 100 * np.log(d[t]["L"] / b["L"])); b5 = d["I5"]
        s = lambda t, b=b: "%+6.2f/%+5.2f" % pc(t, b); r = lambda x: x[1] / x[0]
        T = pc("T225"); g = pc("gap.5"); m = pc("mu+20%"); T5 = pc("I5 T225", b5)
        rows[name, mu] = (T, g, m)
        print(f"{name}, low-field permeability {mu:.0f}: R {b['R']:.2f} ohm, L {b['L']:.1f} uH")
        print(f"   +200 K, resistivity only {s('T225')} ({T[0]/200:.3f} % per K; at 5 A {T5[0]/200:.3f}) | first 100 K {s('T125')} | permeability +20 % {s('mu+20%')} (at 5 A {s('I5 mu+20%', b5)}) | saturation -4 % {s('Js-4%')}")
        print(f"   gap +0.25 mm {s('gap.25')} | +0.5 {s('gap.5')} | +1 {s('gap1')} | base 200 mm {s('rad100')} | 160 mm {s('rad80')} | 240 mm {s('rad120')} | 5 A {s('I5')} | 28 A {s('I28')} | 38 kHz {s('f38')} | 55 kHz {s('f55')}")
        print(f"   1 % of R = {200/T[0]:.0f} K; 0.5 mm of gap reads {-g[0]/T[0]*200:.0f} K low by R alone, {g[1]/T[1]*200:+.0f} K by L alone | L against R: temperature {r(T):.2f}, permeability {r(m):.2f}, gap {r(g):.2f}, size {r(pc('rad100')):.2f}")
        A = np.array([[T[0] / 200, g[0] / .5], [T[1] / 200, g[1] / .5]]); I = np.linalg.inv(A); sig = np.array([.5, .15]); print(f"   both together: 0.5 % of R and 0.15 % of L wrong = {np.hypot(*(I[0]*sig)):.0f} K and {np.hypot(*(I[1]*sig)):.2f} mm")
    print()
# moved sideways: base edge averaged round the circle
print("Pan moved sideways (edge averaged round the circle, C; an axisymmetric model cannot do better):")
for (name, mu) in rows:
    d = {r["tag"]: np.log([r["R"], r["L"]]) for r in E if r["pan"] == name and r["mu"] == mu}; Y = np.array([d[k] for k in ("rad80", "rad90", "rad100", "base", "rad120")]); ph = np.linspace(0, 2*np.pi, 48, endpoint=False); T = (d["T225"] - d["base"]) / 200; o = []
    for rad in (90, 100, 110):
        ed = CubicSpline((80, 90, 100, 110, 120), Y); f = lambda s: ed(rad + s * np.cos(ph)).mean(0)
        for s in (5, 10, 20 if rad == 100 else 10): v = f(s) - f(0); o.append(f"{2*rad} mm by {s}: R {100*v[0]:+.2f} L {100*v[1]:+.2f} % = {v[0]/T[0]:+.0f} K")
    print(f"  {name} {mu:.0f}: " + "; ".join(dict.fromkeys(o)))
