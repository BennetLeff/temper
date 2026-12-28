"""Hand sums for questions 2 and 3: whose glow is it, and what an unknown emissivity costs. python3 signals.py > out/signals.txt     All C, on the measured HighTrans curve at 4 mm; states of glass and pan from the thermal model or as stated."""
import numpy as np
from radio import *
A = lambda *v: [np.array(float(x)) for x in v]; b = {k: Band(k) for k in BANDS}; g = np.random.default_rng(77)
STATE = {"heating": lambda T: (A(*(25 + (T - 25) * np.array([.66, .60, .56, .54]))), 40.), "holding": lambda T: (A(*(25 + (T - 25) * np.array([.95, .94, .93, .92]))), 55.)}    # shares of the pan's rise, from the recorded cooks (gap 0.1 to 0.7 mm)
print("1. Share of the light that comes from the pan (rest: the glass and what it mirrors), and how many K of pan one K of error in the glass temperature costs")
for st in STATE:
    print(f"  {st}: glass top to bottom at", [f"{float(x):.0f}" for x in STATE[st](200)[0]], "with the pan at 200 C")
    for nm in ("1.5-2.6", "3-5", "3.4-4.2", "3.6-4.0"):
        for e in (.15, .3, .6, .95):
            r = []
            for T in (30, 60, 100, 150, 200, 250):
                Tg, Ts = STATE[st](T); E, P = A(e, T); s = b[nm].signal(E, P, Tg, np.array(Ts)); p = b[nm].look(0, E, P); d = b[nm].signal(E, P, [x + 1 for x in Tg], np.array(Ts)) - s; r.append(f"{100*p/s:3.0f} % {d/b[nm].slope(E, P):4.1f}")
            print(f"    {nm:8s} e {e:.2f}  at 30/60/100/150/200/250 C: " + " | ".join(r))
print("\n2. Error in K from an emissivity taken as 0.5, glass temperature known exactly")
def err(nm, e, T, st, eg, dTg=0.):
    Tg, Ts = STATE[st](T); s = b[nm].signal(np.array(e), np.array(float(T)), Tg, np.array(Ts)); return float(b[nm].invert(s, np.array(eg), [x + dTg for x in Tg], np.array(Ts))) - T
for st in STATE:
    for nm in ("1.5-2.6", "3.4-4.2"):
        for e in (.15, .3, .7, .95): print(f"    {st} {nm:8s} true e {e:.2f}  at 80/100/150/200/250 C: " + " / ".join(f"{err(nm, e, T, st, .5):+5.0f}" for T in (80, 100, 150, 200, 250)))
print("\n3. Remedies: emissivity error each leaves, and K at 200 C, 3.4-4.2 um. Pans 0.15 to 0.95 evenly, 4000 draws; half / 90 % within")
N = 4000; e = g.uniform(.15, .95, N)
def spread(eg, T, st, dTg=0., nm="3.4-4.2", e=e):
    Tg, Ts = STATE[st](T); one = np.ones(N); s = b[nm].signal(e, T * one, [x * one for x in Tg], Ts * one); x = b[nm].invert(s, np.clip(eg, .05, .99), [y * one + dTg for y in Tg], Ts * one) - T; return f"{np.median(abs(x)):4.1f} / {np.percentile(abs(x), 90):5.1f}"
dg = g.normal(0, 2, N)
def rows(nm, eg): r = eg / e - 1; print(f"    {nm:66s} e wrong by {100*np.median(abs(r)):3.0f} / {100*np.percentile(abs(r),90):3.0f} %   heating {spread(eg, 200, 'heating')} K   holding {spread(eg, 200, 'holding')} K   holding, glass 2 K (sigma) unsure {spread(eg, 200, 'holding', dg)} K")
rows("nothing: 0.5 for all", np.full(N, .5))
for k in (.03, .1, .3): rows(f"reflected light (LED), share of the mirrored light caught known to {100*k:.0f} %", 1 - (1 - e) * (1 + g.normal(0, k, N)))
def learn_at(T, st, dT, dG):
    Tg, Ts = STATE[st](T); one = np.ones(N); s = b["3.4-4.2"].signal(e, T * one, [x * one for x in Tg], Ts * one); lo, hi = np.full(N, .02), np.full(N, .999); P = T + dT; G4 = [x * one + dG for x in Tg]
    for _ in range(30): m = (lo + hi) / 2; up = b["3.4-4.2"].signal(m, P, G4, Ts * one) < s; lo = np.where(up, m, lo); hi = np.where(up, hi, m)
    return (lo + hi) / 2
rows("learned at a rolling boil: base known to 3 K, glass to 1 K", learn_at(108., "holding", g.normal(0, 3, N), g.normal(0, 1, N)))
rows("the same, glass still colder (soon after boiling starts)", learn_at(108., "heating", g.normal(0, 3, N), g.normal(0, 1, N)))
rows("learned against a contact sensor good to 6 K, holding at 200 C", learn_at(200., "holding", g.normal(0, 6, N), g.normal(0, 1, N)))
print("   two bands, 2.0-2.6 and 3.4-4.2, solved for temperature and one emissivity; the two emissivities really differ by a scatter of:")
for k in (0., .03, .1, .2):
    for st in STATE:
        T = 200.; Tg, Ts = STATE[st](T); one = np.ones(N); e2 = np.clip(e * np.exp(g.normal(0, k, N) if k else 0 * one), .03, 1); G4 = [x * one for x in Tg]; s1, s2 = b["2.0-2.6"].signal(e2, T * one, G4, Ts * one), b["3.4-4.2"].signal(e, T * one, G4, Ts * one); lo, hi = np.full(N, .02), np.full(N, .999)
        f = lambda m: b["2.0-2.6"].invert(s1, m, G4, Ts * one) - b["3.4-4.2"].invert(s2, m, G4, Ts * one)
        c = np.linspace(.03, .999, 60); F = np.array([abs(f(np.full(N, v))) for v in c]); m = c[F.argmin(0)]; x = b["2.0-2.6"].invert(s1, m, G4, Ts * one) - T; print(f"      {100*k:3.0f} %, {st}: {np.median(abs(x)):4.1f} / {np.percentile(abs(x), 90):5.1f} K")
print("\n4. Noise, K of pan at 1 s, thermopile with D* 0.6e8 (the paper's Table 3), 0.5 mm2, 35 degrees across, 3.4-4.2 um; and an InAsSb diode D* 1e9, 4 mm2")
for nm, D, ar in (("thermopile", .6e8, .5e-6), ("InAsSb", 1e9, 4e-6)):
    for x in (.15, .5, .95): sl = [float(b["3.4-4.2"].slope(np.array(x), np.array(float(T)))) * np.pi * np.sin(np.radians(17.5)) ** 2 * ar for T in (30, 60, 100, 200)]; print(f"    {nm:10s} e {x:.2f}  at 30/60/100/200 C: " + " / ".join(f"{np.sqrt(ar*1e4)/D/v:5.2f}" for v in sl))
