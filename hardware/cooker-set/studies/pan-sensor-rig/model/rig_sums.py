#!/usr/bin/env python3
"""Hand sums for the rig. ~/.local/share/temper/cadenv/bin/python rig_sums.py > rig_sums.txt     (seconds). Nothing here is measured."""
import math
import numpy as np
from scipy.optimize import brentq
from scipy.special import i0, i1, k0, k1
SB = 5.67e-8; ROOM = 25.
def h(T, eps=.8, conv=7.): a, b = T + 273.15, ROOM + 273.15; return conv + eps * SB * (a * a + b * b) * (a + b)      # still air and radiation, W/m2K; 7 is a guess, 5 to 10
WOOL = .08                                                                         # ceramic fibre blanket near 200 C, W/mK, handbook

print("1. Heat the block must give, pan's middle at 250, block 76 x 76 x 19 in the pan, 25 mm wool over it and under the plate")
def pan_power(Rp, k, t, plate=.05, Tm=250., wool=.025):
    """middle to radius .043 (block) at Tm, the rest of the pan a round fin losing heat above and below; 100 x 100 plate under the middle with wool"""
    rb = .043; hh = 2 * h(180.); m = math.sqrt(hh / (k * t)); a, b = m * rb, m * Rp
    fin = 2 * math.pi * k * t * a * (k1(a) * i1(b) - i1(a) * k1(b)) / (k0(a) * i1(b) + i0(a) * k1(b)) * (Tm - ROOM)
    under = .0058 * (Tm - ROOM) / (wool / WOOL + 1 / 12); top = .0058 * 2.0 * (Tm - ROOM) / (wool / WOOL + 1 / 12); return fin + under + top, under / .0058
for n, Rp, k, t in (("small iron skillet, base 125", .0625, 50, .005), ("iron, base 200", .100, 50, .005), ("clad steel, base 150", .075, 90, .0025), ("clad steel, base 200", .100, 90, .0025), ("thin steel, base 150", .075, 16, .0010)):
    W, q = pan_power(Rp, k, t); print(f"   {n:30s}{W:6.0f} W;  flux down through the middle {q:4.0f} W/m2, so pan's underside is {q * t / k:.2f} K under its inside")
print("   without wool under the plate that flux is about %.0f W/m2: %.2f K through 5 mm of iron, %.2f through clad 2.5" % (225 * h(250.), 225 * h(250.) * .005 / 50, 225 * h(250.) * (.001 / 16 + .0015 / 200)))
C = .0762 ** 2 * .019 * 2700 * 900 + 1.0 * 480
print(f"   warm-up of block and 1 kg of iron with 120 W, 45 W lost on the way: {C * 225 / 75 / 60:.0f} min")
f = lambda T, W, G: G * (T - ROOM) - W
print("\n2. Heater stuck on (switch shorted, nobody there): where it would settle")
for n, W, G250 in (("block in a small pan, 3 heaters", 120., pan_power(.0625, 50, .005)[0] / 225), ("the same, 2 heaters", 80., pan_power(.0625, 50, .005)[0] / 225)):
    print(f"   {n:36s}{ROOM + W / G250:5.0f} C by a straight line (radiation makes it less): the cut-out is needed")
print("   Small oven: the block with strips on it and an aluminium lid, 76 x 76 x 40 in all, ceramic wool round it in a steel tin")
for w in (.025, .05):
    a, z = .076, .040; Sh = (2 * a * a + 4 * a * z) / w + .54 * (8 * a + 4 * z) + 8 * .15 * w; G = Sh * .07 + .03          # shape factor of a box in wool; wool at its mean heat .07 W/mK; .03 W/K for leads and vent, a guess
    print(f"   wool {w * 1000:.0f} mm: needs {G * 235:.0f} W at 260, {G * 275:.0f} W at 300; 120 W stuck on would go far over 500 C: the cut-out is needed. Two 40 W / 24 V heaters on 12 V give 20 W: stuck on {ROOM + 20 / G:.0f} C, three 30 W: {ROOM + 30 / G:.0f} C")
print("   So for a long run the supply itself can be the limit: 12 V, and wool taken away until full power, never switched, settles between 270 and 300 C. To be measured, not trusted from this sum.")
print("\n3. What hours in a hotter oven are worth at 260, by activation energy")
R = 8.314; F = lambda E, T: math.exp(E * 1e3 / R * (1 / 533.15 - 1 / (T + 273.15)))
print("   kJ/mol        " + "".join(f"{e:8d}" for e in (70, 100, 130, 200, 268)))
for T, H in ((300, 14), (300, 24), (300, 50), (300, 129), (300, 332), (280, 100), (315, 24)): print(f"   {H:4d} h at {T}  " + "".join(f"{H * F(e, T):8.0f}" for e in (70, 100, 130, 200, 268)))
half = lambda c: 1000 * (254 / c) ** (math.log(1000) / math.log(321 / 254))              # the published one-part moisture-cure silicone of study/age.py, not RTV106
fail = lambda c: half(c) * math.log2(400 / 45)
print("   That paper's rubber, started at 400 % stretch: down to the failing 45 % after h: " + ", ".join(f"{c} C {fail(c):.0f}" for c in (240, 250, 260, 280, 300)))
print(f"   and has {400 * .5 ** (1000 / half(260)):.0f} % left after 1000 h at 260. So S1 is not hopeless, and the margin in time is only {fail(260) / 1000:.1f}")
print("   How many hours of cooking are 1000 h at 260? One hour a week at 250, one at 200, five under 150, in wear hours at 260 a year:")
for e in (70, 130, 268): u = 52 * (F(e, 250) + F(e, 200) + 5 * F(e, 150)); print(f"     {e} kJ/mol: {u:5.1f} a year; 1000 h last {1000 / u:.0f} years. A busy kitchen, 2 h a day at 250: {730 * F(e, 250):.0f} a year, {1000 / (730 * F(e, 250)):.1f} years")

print("\n4. A pan pushed sideways over the cap: how far does the cap walk off its pin?")
def side(G=.5, t=.5, a=4.5, b=8.7, n=400):
    """stiffness N/mm sideways of a flat rubber ring, rim b fixed, inner edge a moved as one piece. Plane stress, nu .5, u = U(r) cos, v = V(r) sin, by energy"""
    r = np.linspace(a, b, n + 1); E = 3 * G; D = E / .75 * np.array([[1, .5, 0], [.5, 1, 0], [0, 0, .25]]); Kk = np.zeros((2 * n + 2,) * 2)
    for i in range(n):
        d = r[i + 1] - r[i]; m = (r[i] + r[i + 1]) / 2; N = [.5, .5]; dN = [-1 / d, 1 / d]; B = np.zeros((3, 4))
        for j in (0, 1): B[0, 2 * j] = dN[j]; B[1, 2 * j] = N[j] / m; B[1, 2 * j + 1] = N[j] / m; B[2, 2 * j] = -N[j] / m; B[2, 2 * j + 1] = dN[j] - N[j] / m
        Kk[2 * i:2 * i + 4, 2 * i:2 * i + 4] += B.T @ D @ B * math.pi * m * d * t
    u = np.zeros(2 * n + 2); u[0], u[1] = 1, -1; fr = np.arange(2, 2 * n); u[fr] = -np.linalg.solve(Kk[np.ix_(fr, fr)], Kk[np.ix_(fr, [0, 1])] @ u[[0, 1]]); return u @ Kk @ u
k1_, kc = side(), side(a=8.6)
thin = 2 * math.pi * .5 * .5 * 8.65 / .1 * (1 + 4) / 2; print(f"   check, very thin ring: {kc:.0f} N/mm, handbook strip in half pull, half shear {thin:.0f}"); assert abs(kc / thin - 1) < .1
print(f"   ring, taken as flat and tight: {k1_:.1f} N/mm new, {4 * k1_:.0f} aged. It hangs in a bow, so at first it gives almost nothing: this is the stiffest it can be")
for mu in (.2, .4, .7):
    print(f"   friction {mu}: pan drags the cap with {mu * 2.2:.2f} N, pin holds back at most {.25 * 2.2:.2f}; the cap goes at least {max(mu - .25, 0) * 2.2 / k1_:.2f} mm sideways, plus the slack of the bow, up to about {8 / 3 * .7 ** 2 / 4.2:.1f}")
print("   The drawing's own limit is 0.3 off the pin, at 0.4 the cap no longer lies down flat. So a pan pushed sideways may leave it wrong; a cap left one degree untrue reads about 1 K lower still (rig_heat.txt), so this costs accuracy, not safety. No test in TESTS.md looks: the rig's test 3 does.")
