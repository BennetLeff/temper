#!/usr/bin/env python3
"""s59's copper in the box (../enclosure/board.py) with two things that model leaves out: the heat of the parts under the transistors and in the gate drive, and the transistors' leads.
The parts' watts are those of the older board's heat model (power stage, round 5, b3/inputs/native21-board-heat-sources-c28.json, at 29.4 A); each stands in the same place on s59 within 5 mm.
Left out still: the capacitors, PS2, choke and relay parts away from the transistors (L1, K1, R153, F1 are in board.py). A first estimate, not a check. R5's heat goes into a 5 mm square.
Run: ~/.local/share/temper/cadenv/bin/python -B s59_parts.py > s59_parts.txt"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../enclosure"))
import air, board as b
PARTS = {"R5": (37.8, 12.6, .864), "R10": (62.6, 12.4, .217), "R12": (44.6, 12.4, .217), "R18": (4.5, 12.4, .217), "R20": (22.5, 12.4, .217), "R53": (73.6, 17.9, .063), "R54": (55.6, 17.9, .063),
         "R57": (15.5, 17.9, .063), "R58": (33.5, 17.9, .063), "U41": (56.5, 66.2, 1.029), "U42": (10.2, 61.2, 1.029), "U26": (115.4, 81.1, .903), "U1": (80, 51, .103), "U2": (33, 51, .103), "U3": (118.3, 61.8, .16)}
LEADS, DRAIN = 0.0845, ((67.5, 4.4), (49.5, 4.4), (9.4, 4.4), (27.4, 4.4))           # W/K, the older model's drain_lead_conductance(); Q2, Q3, Q5, Q6
G = json.load(open(os.path.join(HERE, "../enclosure/cut/frame.json")))["AIR"]
heat, solve = b.heat_map, b.solve


def parts(coil):
    p = np.zeros_like(b.X)
    for r, (x, y, w) in PARTS.items():
        half = 2.5 if r[0] == "R" else 5; m = ((abs(b.X - x) < half) & (abs(b.Y - y) < half) & b.ON).astype(float)
        p += w * ((coil / 29.4) ** 2 if r == "R5" else 1) * m / m.sum()
    return p


def with_leads(case):
    def f(h, t, p):
        a, e = h * b.G ** 2, np.zeros_like(h)
        for x, y in DRAIN: m = (np.hypot(b.X - x, b.Y - y) < 2.5) & b.ON; e[m] += LEADS / m.sum()
        return solve((a + e) / b.G ** 2, (a * t + e * case) / (a + e), p)
    return f


print(f"Copper of s59, C (x, y), limit {b.LIMIT:.0f}. {sum(q[2] for q in PARTS.values()):.1f} W of parts added at 29.4 A; a transistor's middle lead carries {LEADS} W per K to its case")
for name, inlet, share, coil, wall in (("35 C kitchen, 15 and 28 A", 40, 1, 28, 15), ("the same, 16.5 and 29.4 A", 40, 1, 29.4, 16.5), ("40 C kitchen, 26 A", 45, 1, 26, 15), ("40 C kitchen, fans at 80 %, 28 A", 45, .8, 28, 15), ("40 C kitchen, fans at 80 %, 26.5 A", 45, .8, 26.5, 15),
                                       ("35 C kitchen, fans at 80 %, 26 A", 40, .8, 26, 15)):
    print(name); q = air.right_fan(G, air.SPEED * share)[1]
    for what, more, case in (("as board.py", 0, 0), ("with the parts", 1, 0), ("and leads, cases at 85 C", 1, 85), ("and leads, cases at 100 C", 1, 100)):
        b.heat_map = (lambda w, c, *a, **k: heat(w, c, *a, **k) + parts(c)) if more else heat
        b.solve = with_leads(case) if case else solve
        print(f"   {what:26s} " + "  ".join(f"{t:4.0f} ({x:.0f},{y:.0f})" for t, x, y in b.spots(b.temps(inlet, q, wall=wall, coil=coil))))
