#!/usr/bin/env python3
"""The air bead over relay K1 (controller J2.4): what it should read when the right fan's air fails though the fan turns, and what the program's limit then does. Same sums as board.py and
layout.py: 5 C more than the kitchen for air coming round, K1's contact 5 and 10 mohm. The openings are closed step by step; the fan keeps its speed, so its speed reading stays good.
Nothing here is measured. Air at the bead: board.py's own for the strip behind the lane, inlet plus twice the board's whole rise. K1's body also warms the bead by touch and radiation: not in
this sum, and to the safe side. A fan that blows BACKWARDS is not in this sum either: the air then comes in past K1, and the bead reads cool. It cannot see that.
Run: ~/.local/share/temper/cadenv/bin/python -B air_bead.py > air_bead.txt"""
import json, os, re
import air, board as B
g = json.load(open(os.path.join(B.HERE, "cut/frame.json")))["AIR"]
H = open(os.path.join(B.HERE, "../../../firmware/components/control/board_watch.h")).read()
WARN, FULL, NONE, STOP = (float(re.search(r"AIR_BEAD_%s_C\s+([\d.]+)f" % n, H).group(1)) for n in ("WARN", "FULL", "NONE", "STOP"))
cap = lambda t: min(1.0, max(0.0, (NONE - t) / (NONE - FULL)))
print("Limits read from the firmware: warning %.0f C, less power from %.0f, none at %.0f, stop %.0f" % (WARN, FULL, NONE, STOP))
print("The place drawn for the bead (bead_place.txt) reads less when the openings clog: 47.6 C at 18 % open, 51.2 at 9 %. The warning then comes only at about 8 % open (30 in a 40 C kitchen); thermostat K18 on the copper opens before that, at 30 to 21 %, or from the start with a bad contact. The board's hottest copper passes the laminate's 130 C before either (OPEN.md H37).")
print("openings: share of what is drawn. Copper: hottest place with K1's contact at 5 and 10 mohm; limit %.0f C, laminate 130" % B.LIMIT)
print("                 air through    without the limit          with it: share of full power, bead, copper")
for room in (35.0, 40.0):
    for o in (1.0, 0.5, 0.35, 0.25, 0.18, 0.13, 0.09, 0.06, 0.04, 0.02):
        def at(p):                                             # p: share of 28 A squared
            q = air.right_fan(g, 0.35 + 0.65 * p, openings=o)[1]
            flow = q["lane"] + q["under"] + q["over"]
            return q, flow, room + 5 + 2 * B.BOARD_W * (0.15 + 0.85 * p) / (air.RHO * air.CP * flow)
        lo, hi = 0.0, 1.0
        for _ in range(30):                                    # where the limit and the bead agree
            m = (lo + hi) / 2; lo, hi = (m, hi) if cap(at(m)[2]) >= m else (lo, m)
        hot = lambda p: "%4.0f %4.0f" % tuple(B.peak(room + 5, at(p)[0], wall=15 * p ** 0.5, coil=28 * p ** 0.5, mohm=r) for r in (5.0, 10.0))
        print("room %.0f  %4.2f  %4.1f CFM  %5.1f C  %s        %3.0f %%  %5.1f C  %s" % (room, o, at(1.0)[1] / air.CFM, at(1.0)[2], hot(1.0), 100 * hi, at(hi)[2], hot(hi)))
