#!/usr/bin/env python3
"""What could bring s59's copper under its limits, one thing at a time and together, by ../enclosure/board.py. Nothing here is drawn, fitted or measured. * is the one recommended; its strap on sw_a needs two holes beside T1, the only change of the board. The rows without sw_a need none.
Straps: insulated copper, 8 x 1 mm, soldered to pins the board already has or to plated holes it would get; they run over the pour of the same net, so the loop does not grow. Share of the current they take: 3/4
(8 x 1 x 250 mm is about 1.0 mohm at 43 kHz, both faces 0.32 deep, against 7 to 8 for the pour: 7/8 by resistance alone; 1/2 is tried too). What is left in the pour heats it by the square.
Air on top: a guide over the strip x 0 to 120, y 0 to 50, so that the 13 CFM that now spread over the whole board go through it; h there at least 25 instead of 8, a guess for 4 to 5 m/s.
Run: ~/.local/share/temper/cadenv/bin/python -B cures.py > cures.txt    (about 12 min)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../enclosure"))
import air, board as b
G = json.load(open(os.path.join(HERE, "../enclosure/cut/frame.json")))["AIR"]; fans = lambda s: air.right_fan(G, air.SPEED * s)[1]
Q = {s: fans(s) for s in (1., .9, .8)}
CASES = [("35 C, 15/28 A", 40, 1., {}), ("16.5/29.4 A", 40, 1., dict(wall=16.5, coil=29.4)), ("40 C, fans 90 %", 45, .9, {}), ("40 C, fans 80 %", 45, .8, {}), ("K1 10 mohm", 40, 1., dict(mohm=10.)), ("half air at K1", 40, 1., dict(strip=.5))]
NONE = dict(b.STRAP); left = lambda phi: (1 - phi) ** 2; leg = lambda phi: 1 - left(phi) * .93 - .07 * (1 + phi ** 2)      # Q3's own way is 93 % of leg_ret's heat; Q6's 7 % carries what the joint brings too
ab, all3 = dict(sw_a=left(.75), sw_b=left(.75)), dict(sw_a=left(.75), sw_b=left(.75), q3=leg(.75))
two = dict(sw_b=left(.75), q3=leg(.75))
ROWS = [("as it is", {}, 1.), ("R5 0.5 mohm", {}, .5), ("strap on sw_b", dict(sw_b=left(.75)), 1.), ("straps on sw_a and sw_b", ab, 1.), ("and Q3's pin joined to Q6's", all3, 1.), ("the same, straps taking half", dict(sw_a=.25, sw_b=.25, q3=leg(.5)), 1.), ("Q3's pin joined to Q6's alone", dict(q3=leg(.75)), 1.), ("sw_b strap and Q3 to Q6", two, 1.), ("air guide on top", dict(top=25.), 1.),
        ("sw_b and the guide", dict(sw_b=left(.75), top=25.), 1.), ("sw_b, Q3 to Q6 and the guide", dict(two, top=25.), 1.), ("the same, straps taking half", dict(sw_b=.25, q3=leg(.5), top=25.), 1.), ("* three straps and the guide", dict(all3, top=25.), 1.), ("* the same, straps taking half", dict(sw_a=.25, sw_b=.25, q3=leg(.5), top=25.), 1.), ("* and h 18 on top, not 25", dict(sw_a=.25, sw_b=.25, q3=leg(.5), top=18.), 1.)]
R5 = b.COIL2["R5"]


def set_(strap, r5):
    b.STRAP.update({**NONE, **strap}); b.COIL2["R5"] = R5 * r5; b.W_COIL2 = b.on_pads(b.COIL2)


def temps(inlet, share, **k): return b.temps(inlet, Q[share], share=share, **k)


def most(inlet, share, target=104.0):
    """Coil current that keeps the copper at the target, the wall at 15 A"""
    f = lambda a: float(b.np.nanmax(temps(inlet, share, coil=a))); lo, hi = 14.0, 30.0
    for _ in range(8): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) <= target else (lo, m)
    return lo


if __name__ == "__main__":
    print("Hottest copper of s59, C (x, y), limit 105. 28 A in the coil and 15 from the wall unless said.")
    print(f"{'':34s}" + "".join(f"{n:>18s}" for n, *_ in CASES), flush=True)
    for name, strap, r5 in ROWS:
        set_(strap, r5); o = [b.spots(temps(i, s, **k), 1)[0] for _, i, s, k in CASES]; print(f"{name:34s}" + "".join(f"{t:8.1f} ({x:3.0f},{y:3.0f})" for t, x, y in o), flush=True)
    print("\nMost coil current that keeps it at 104 C, the wall at 15 A:")
    for name, strap in (("as it is", {}), ("sw_b, Q3 to Q6 and the guide", dict(two, top=25.)), ("* with straps half, h 18", dict(sw_a=.25, sw_b=.25, q3=leg(.5), top=18.)), ("all three straps", all3), ("* three straps and the guide", dict(all3, top=25.))):
        set_(strap, 1.); print(f"  {name:32s} 35 C kitchen {most(40, 1.):.1f} A; 40 C {most(45, 1.):.1f}; 40 C, fans 90 % {most(45, .9):.1f}; 40 C, fans 80 % {most(45, .8):.1f}   (30 is as far as it looks)", flush=True)
    print("\nOther places over 105 C, not helped by any of that: R152, the resistor in K1's coil lead, 0.9 W into small pads, with slow fans at part load (15 x (A / 28)^2 from the wall):")
    set_({}, 1.)
    for a, order in ((12, .47), (16, .56), (20, .68)):
        for share, room in ((1., 35), (.8, 40)): s = order * share; t = b.temps(room + 5, fans(s), wall=15 * (a / 28) ** 2, coil=a, share=s); print(f"  {a} A, {room} C kitchen, fans at {100 * share:.0f} % of their order: {b.np.nanmax(t[(abs(b.X - 195) < 8) & (abs(b.Y + 31) < 5)]):.0f} C", flush=True)
