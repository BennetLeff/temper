#!/usr/bin/env python3
"""What the thermocouples of BENCH-S57 G4 should read, by ../enclosure/board.py, guide in, hottest layer within 1 mm of each place. Nothing here is measured.
Run: ~/.local/share/temper/cadenv/bin/python -B places.py > places.txt    (about 1 min)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../enclosure"))
import numpy as np, air, board as b
PLACES = [("W17, transistor Q2's source", 74.8, 9.5), ("fuse F1", 256.5, 7.0), ("relay K1, contact pin", 249.0, -15.0), ("supply U42", 14.0, 55.5), ("supply U41", 60.5, 61.0), ("R152", 192.0, -31.0),
          ("shunt R5", 38.0, 15.0), ("Q3's middle pin side", 53.0, 9.0), ("W19, end by BR1", 93.0, 13.0), ("W11, underneath", 62.0, 21.0)]
steps = (17.5, 20., 22., 24., 26., 28.)                                  # A in the coil; the wall's current with its square, 15 A at 28
G = json.load(open(os.path.join(HERE, "../enclosure/cut/frame.json")))["AIR"]; fans = lambda s: air.right_fan(G, air.SPEED * s)[1]
told = lambda a: min(1., .35 + .65 * (a / 28) ** 2)                      # the fans' order at a A in the coil (firmware/components/control/box_fans.h)


def read(t, x, y):
    near = (abs(b.X - x) <= 1) & (abs(b.Y - y) <= 1); return float(np.nanmax(np.where(near, t, np.nan)))


print("Copper at the thermocouples of BENCH-S57 G4, C, by our sums: a room at 25 C, both fans at the speed they are told, the wall's current with the square of the coil's, 15 A at 28 A. Last two: 35 C, and 40 C with fans at 80 %")
t = [b.temps(30, fans(told(a)), share=told(a), coil=a, wall=15 * (a / 28) ** 2) for a in steps] + [b.temps(40, fans(1.), share=1.), b.temps(45, fans(.8), share=.8)]
print(f"  {'fans told, % of full':32s}" + "".join(f"{100 * told(a):10.0f}" for a in steps))
print(f"{'':34s}" + "".join(f"{a:>8.1f} A" for a in steps) + f"{'28 A, 35 C':>13s}{'28 A, 40 C, 80 %':>19s}")
for n, x, y in PLACES: print(f"  {n + f' ({x:.0f}, {y:.0f})':32s}" + "".join(f"{read(q, x, y):10.0f}" for q in t[:-2]) + f"{read(t[-2], x, y):13.0f}{read(t[-1], x, y):19.0f}")
print("  hottest of all                  " + "".join(f"{float(np.nanmax(q)):10.0f}" for q in t[:-2]) + f"{float(np.nanmax(t[-2])):13.0f}{float(np.nanmax(t[-1])):19.0f}")
