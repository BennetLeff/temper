#!/usr/bin/env python3
"""What the oven test can tell. ~/.local/share/temper/cadenv/bin/python age.py > age.txt (10 s)
Data: a silicone maker's paper, table 5, "1-part moisture cure" adhesive, 500 % stretch when new: half its stretch is gone after 1000 h at 254 C, 1 h at 321 C, 1 min at 340 C (https://www.electronics.org/system/files/technical_resource/E2%26S35_01.pdf).
The same kind of rubber as RTV106, not the same rubber. Its law: hours = a power of the temperature in C."""
import math
import numpy as np
R = 8.314; K = lambda c: c + 273.15; n = math.log(1000) / math.log(321 / 254)
half = lambda c: 1000 * (254 / c) ** n
print(f"that paper's rubber, hours to lose half its stretch (power {n:.1f}): " + ", ".join(f"{c} C {half(c):.0f}" for c in (240, 250, 260, 270, 280, 290, 300)))
print("between 260 and 300 C this is like an activation energy of %.0f kJ/mol; another paper on silicone rubber gives 70 to 101 (seen in a search result)" % (R * math.log(half(260) / half(300)) / (1 / K(260) - 1 / K(300)) / 1e3))
f = lambda e, c: math.exp(e * 1e3 / R * (1 / K(260) - 1 / K(c)))
print("\nWhat 100 h in a hotter oven are worth at 260 C, h, by activation energy, kJ/mol")
print("        " + "".join(f"{e:8d}" for e in (70, 100, 140, 270)))
for c in (279, 280, 300): print(f"  {c} C" + "".join(f"{100 * f(e, c):8.0f}" for e in (70, 100, 140, 270)))
print("  So a pass of 100 h at 279 C stands for 170 to 300 h at 70 to 140 kJ/mol, not for 1000.")

rng = np.random.default_rng(1); SD = .12                                     # scatter of one oven's time: 3 strips a reading, readings a factor 2.5 apart. A guess
def times(temps, E=130., mix=0., E2=300.):
    """true hours at each heat, 1000 at 260. mix: a second reaction, energy E2, that at 300 C ages mix times as fast as the first"""
    rate = lambda c: f(E, c) + mix * f(E, 300) * f(E2, c) / f(E2, 300); return np.array([1000 * rate(260) / rate(c) for c in temps])
def tests(temps, N=4000, **k): return np.log(times(temps, **k)) + rng.normal(0, SD, (N, len(temps)))
def line(temps, y, at):
    x = np.array([1 / K(c) for c in temps]); p = np.polynomial.polynomial.polyfit(x, y.T, 1); return p[0] + p[1] / K(at)
print("\nA straight line through ln(hours) against 1/T, 4000 made-up tests, true time at 260 C 1000 h, 130 kJ/mol. Forecast for 260 C over the truth, 5 % to 95 %")
for t, note in (((280, 300), "two hot ovens only"), ((280, 290, 300), "three hot ovens"), ((260, 280, 300), "the plan, 260 itself among them")):
    print(f"  {str(t):18s} {note:34s}" + ";   ".join(f"{w} {a:.2f} to {b:.2f}" for w, mix in (("law holds", 0.), ("PLANTED, a second reaction, 5 times the first at 300 C", 5.)) for a, b in [np.percentile(np.exp(line(t, tests(t, mix=mix), 260)) / 1000, (5, 95))]))
T3 = (260, 280, 300); gap = lambda y: y[:, 1] - line((260, 300), y[:, [0, 2]], 280); lim = np.percentile(abs(gap(tests(T3))), 95)
print(f"  With the plan, the 280 C point lies within a factor {math.exp(lim):.2f} of the line between the other two in 95 % of tests when the law holds; with the planted reaction it lies outside in {100 * (abs(gap(tests(T3, mix=5.))) > lim).mean():.0f} %")
a = times((280, 300)); print(f"  Hours at 280 and 300 C that stand for 1000 at 260: {a[0]:.0f} and {a[1]:.0f} at 130 kJ/mol, {times((280,), E=70.)[0]:.0f} and {times((300,), E=70.)[0]:.0f} at 70")
