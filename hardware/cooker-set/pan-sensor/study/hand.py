#!/usr/bin/env python3
"""Two small sums: how wide a crimp tube gets when it is pressed flat, and what the rim bead reads when it does not touch the glass. ~/.local/share/temper/cadenv/bin/python hand.py > hand.txt"""
import math
OD, ID = .6, .4
print("1. Crimp. The tube's outside keeps its length: two flats and two half circles. Metal = tube wall + lead + strands")
wide = lambda t, d=OD: t + math.pi * (d - t) / 2
inside = lambda t: (wide(t) - t) * t + math.pi * t * t / 4
assert abs(wide(OD) - OD) < 1e-9 and abs(inside(OD) - math.pi * OD ** 2 / 4) < 1e-9                  # not pressed: a round tube
for n, lead, strands in (("Pt100, lead 0.25, two wires folded to 3 strands", .25, 6), ("Pt1000, lead 0.20, one wire folded to 5", .20, 5)):
    fill = math.pi / 4 * (lead ** 2 + strands * .08 ** 2); metal = math.pi / 4 * (OD ** 2 - ID ** 2) + fill; t = OD
    while inside(t) > metal: t -= .0005
    big = 2 * math.sqrt(fill / math.pi / .8)
    print(f"  {n}: solid at {t:.2f} thick, {wide(t):.2f} wide. Hollow at " + ", ".join(f"{s:.2f}: {100 * max(0, 1 - metal / inside(s)):.0f} % ({wide(s):.2f} wide)" for s in (.45, .40, .35)) + f". Lead and strands as a loose bundle: {big:.2f}, the bore is {ID}"); assert big < ID
print(f"  a tube 0.5 / 0.3 would have to take the Pt100's bundle: it does not go in")

print("\n2. Rim bead, a ball end 1.35 across against flat glass; air and radiation in the wedge, its two wires as cooling fins, its pillow half way between glass and ear")
k = lambda T: .0241 * ((T + 273) / 273) ** .81
def bead(Tg, Te, Ta, gap, fill=None):
    n, R, G = 400, .675e-3, 0.
    for i in range(n):
        r = (i + .5) / n * .6e-3; h = R - math.sqrt(R * R - r * r) + gap + .4e-6; a = 2 * math.pi * r * .6e-3 / n; G += a * ((fill or k(Tg)) / (h + (3e-6 if fill else 0)) + (0 if fill else 4 * 5.67e-8 * .8 * (Tg + 273) ** 3))
    if fill: G = min(G, 4 * 1.1 * R)                                          # the glass of the bead itself then limits
    fin = 2 * math.sqrt(20 * math.pi * .2e-3 * 170 * math.pi * 1e-8); pil = .21 * .6e-3 * 2.3
    return (G * Tg + fin * Ta + pil * (Tg + Te) / 2) / (G + fin + pil)
print("  glass / ear / air, C       touching    gap 0.05    0.10    0.20    0.30     glued to the glass with silicone")
for Tg, Te, Ta in ((230, 190, 110), (200, 165, 95), (150, 110, 25)):
    v = [bead(Tg, Te, Ta, g * 1e-3) for g in (.01, .05, .1, .2, .3)]; s = bead(Tg, Te, Ta, 1e-5, .21)
    print(f"  {Tg} / {Te} / {Ta:3d}" + " " * 14 + f"{v[0]:.0f}" + "".join(f"{x - v[0]:+9.0f}" for x in v[1:]) + f"          {s:.0f}: a good sprung one reads {s - v[0]:.0f} under it, one with 0.1 of air {s - v[2]:.0f}"); assert v[0] - v[2] > 8

a = 2.65; A = math.pi * (1.5 ** 2 - .68 ** 2); print(f"  its pillow, rubber of 1.5 MPa, {a} high, squeezed 0.3 when fitted: presses the bead on with {1.5 * A * .3 / a:.1f} N; half forgotten and set 0.1 low, {1.5 * A * .1 / a:.1f} N")

print("\n3. Zinc leaving a brass crimp at 300 C: the vapour over it drifting off through 1 mm of still air, the metal giving it up without limit (it does not: this is the most there can be)")
T = 573.; p = 101325 * 10 ** (6.102 - 6776 / T) * .37; J = .4e-4 * p / 8.314 / T / 1e-3 * 1000 * 3600                 # pressure of solid zinc by the usual handbook line, times zinc's share; mol/m2
print(f"  brass with 37 % zinc: {p:.2g} Pa, in 1000 h {J * 65.4:.0f} g/m2, all the zinc in {J * .0654 / (8450 * .37) * 1e3:.3f} mm of a wall 0.100 thick; at 260 C {10 ** (6776 / T - 6776 / 533.):.2f} of that")
