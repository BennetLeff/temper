#!/usr/bin/env python3
"""What the insides need from ANY case, so that a case can be drawn without touching them. Uses air.py, board.py and sink.py. Paper only: nothing here is measured.
Case meant here: no grille and no vanes in the front; both fans draw through one opening underneath, behind the front edge; the air leaves at the rear and at the left rear.
Run: ~/.local/share/temper/cadenv/bin/python -B case_air.py [--check] > case_air.txt      (about 20 s; --check: exit 1 unless the four asked for pass together and a far smaller way in fails)"""
import contextlib, io, math, sys
sys.dont_write_bytecode = True
import air, board as s59, sink
from corners import F, BOARD_W
G, R, CFM = dict(F["AIR"]), air.RHO / 2, air.CFM
ROOM, BACK = 35.0, 5.0                                   # as layout.py: a hot kitchen, and what comes round again
SINK_W, FACE_W = 90.0, 88.35                             # heat into the heatsink's air; the heat that sink.py's figure is for
OPEN_FACE = (0.5, 50.3e-4)                               # heads lost at the right fan's own open face, and that face, m2: a guess. The vanes' 2 heads go with the front grille
WAY_IN, OUT = 2.0, 2.5                                   # heads lost on the common way in (a turn, a mouth, coarse slots) and at every way out (sink.py's figure; air.py takes 1.0 for the board and 1.5 for the coil, so their openings are scaled here)
WANT = dict(board=1.0, k1=105.0, weak=124.0, exit=78.0, sink=0.396)       # hottest copper, C over the same in the box as drawn, at most: that box is itself over the limit (OPEN.md H37), so a case may only not be worse; K1; coil with jets 40 % weaker (tolerances and a bare patch come on top, 130 at most); air at its thermostat, which opens at 85 or more; C/W


def left(extra, a_out):
    """The left fan's flow against heatsink, outlet and extra(q) Pa on the way in; sink.py's sum with its grille taken off."""
    lo, hi = 1e-4, air.FAN["cfm"] * air.SHARE * CFM
    for _ in range(50):
        q = (lo + hi) / 2
        _, v, re = sink.h_channel(q)
        f = (0.79 * math.log(max(re, 3000)) - 1.64) ** -2 if re > 2300 else 96 / re
        dp = R * (0.5 * (q / OPEN_FACE[1]) ** 2 + (f * 0.133 / sink.DH + 1.5) * v ** 2 + OUT * (q / a_out) ** 2) + extra(q)
        lo, hi = (q, hi) if air.head(1.0, q) > dp else (lo, q)
    return lo


_q = air.right_fan(F["AIR"])[1]
DRAWN, WANT["k1"] = s59.peak(ROOM + BACK, _q), max(105.0, s59.corner(s59.temps(ROOM + BACK, _q, mohm=10)))      # as board.txt has them. K1 too is just over 105 there


def run(way, board_out, sink_out, coil_out, back=BACK, jets=0.6):
    """Clear openings in cm2: the common way in; the ways out for the board, the heatsink and the coil."""
    ql, qr, k = 0.02, 0.021, WAY_IN * R / (way * 1e-4) ** 2
    keep, g = air.VANE_LOSS, {**G, "A_IN": OPEN_FACE[1], "A_OUT": board_out * 1e-4 / math.sqrt(OUT / 1.0), "a_out": coil_out * 1e-4 / math.sqrt(OUT / 1.5)}
    try:
        for _ in range(12):
            air.VANE_LOSS = OPEN_FACE[0] + k * (qr + ql) ** 2 / (R * (qr / OPEN_FACE[1]) ** 2)
            p, q = air.right_fan(g)
            a, b = sum(q.values()), left(lambda x: k * (qr + x) ** 2, sink_out * 1e-4)
            done = abs(a - qr) + abs(b - ql) < 2e-6
            qr, ql = (qr + a) / 2, (ql + b) / 2
            if done: break
    finally:
        air.VANE_LOSS = keep
    t = s59.temps(ROOM + back, q, mohm=10)
    weak, rise = air.winding(q["coil"], G["COIL_W"], jets, ROOM + back, g)
    with contextlib.redirect_stdout(io.StringIO()):
        faces, *_ = sink.solve(ql, plate=0.006, uneven=0.8)
    return dict(right=qr / CFM, left=ql / CFM, board=s59.peak(ROOM + back, q) - DRAWN, k1=s59.corner(t), weak=weak, exit=ROOM + back + rise, sink=(max(faces.values()) - 40) / FACE_W, q=qr + ql, coilq=q["coil"])


good = lambda r: all(r[n] <= w for n, w in WANT.items())
line = lambda r: f"{r['right']:5.0f} {r['left']:5.0f} | {r['board']:5.1f} | {r['k1']:5.1f} | {r['weak']:5.1f} | {r['exit']:4.1f} | {r['sink']:.3f} | {'good' if good(r) else 'NO: ' + ', '.join(n for n in WANT if r[n] > WANT[n])}"
ASK = dict(way=100, board_out=60, sink_out=35, coil_out=20)     # what a case is asked for, all four together
TEST = [dict(way=w) for w in (60, 80, 130)] + [dict(board_out=b) for b in (30, 40, 103)] + [dict(sink_out=x) for x in (15, 25, 50)] + [dict(coil_out=c) for c in (10, 15, 30)]


if __name__ == "__main__":
    print("Clear openings, cm2, for full power without end with the worst coil that is accepted, a 35 C kitchen and 5 more for air that comes round, pan at 100 C.")
    print(f"Wanted: board no more than 1 C hotter than in the box as drawn ({DRAWN:.0f} C, itself over the limit of 105: ../OPEN.md H37); K1 with a 10 mohm contact {WANT['k1']:.1f}, as there; coil with jets 40 % weaker 124; air behind the coil 78; heatsink 0.396 C/W")
    print(f"Taken as lost: {WAY_IN} velocity heads on the way in, {OUT} at each way out. A finer grille or a sharper turn needs more: opening times the root of its heads over these\n")
    print("  way in | board out | heatsink out | coil out |  CFM r   l | board |   K1  | coil  |  air | C/W")
    show = lambda a: print(f"  {a['way']:6d} | {a['board_out']:9d} | {a['sink_out']:12d} | {a['coil_out']:8d} | {line(run(**a))}", flush=True)
    show(ASK); print("  one changed at a time:")
    for t in TEST: show({**ASK, **t})
    tight = {k: round(0.8 * v) for k, v in ASK.items()}
    print("  all four a fifth smaller:"); show(tight)
    r = run(**ASK); up = (r["exit"] - ROOM - BACK) * air.RHO * air.CP * r["coilq"]
    up = (up + BOARD_W + SINK_W) / (air.RHO * air.CP * r["q"])
    print(f"\nAsked of a case, all four together: {ASK['way']} in, {ASK['board_out']} out for the board, {ASK['sink_out']} for the heatsink, {ASK['coil_out']} for the coil. The way in is the one that matters most to the board")
    print(f"Air that comes round: all of it together leaves {up:.1f} C warmer than it came. The {BACK:.0f} C taken above is what comes in if {100 * BACK / (BACK + up):.0f} % of what goes out is drawn in again.")
    print(f"The coil's own air is far the hottest, {r['exit'] - ROOM - BACK:.0f} C over what came in. It leaves high at the rear and must not be led towards the way in.")
    print("\n" + "\n".join(f"{k} = {v}" for k, v in ASK.items()) + f"\nback_share = {BACK / (BACK + up):.2f}")
    if "--check" in sys.argv:
        sys.exit(0 if good(r) and not good(run(**{**ASK, "way": 40})) and BACK / (BACK + up) > 0.3 else 1)
