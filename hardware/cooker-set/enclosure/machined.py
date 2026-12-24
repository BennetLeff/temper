#!/usr/bin/env python3
"""3D files of the machined parts, for the shops: heatsink as cut and drilled, its plate, the 2 mm plate, the brass post. Run with ~/.local/share/temper/cadenv/bin/python; writes step/. --check [folder] reads the STEP files back, compares them solid for solid and writes nothing.
Heatsink and plates: X = along the fins from the end at the fan, Y = up in the box, Z = 0 at the face toward the transistors' plate, fins at -Z. Hole places come from cut.py's drawings; the post's from layout.py."""
import json, os, sys
sys.dont_write_bytecode = True
import build123d as bd, ezdxf
import dims as D
HERE = os.path.dirname(os.path.abspath(__file__))
LU, LV, TB, H, PITCH, FIN = 133.0, 77.0, 5.6, 59.7, 7.9, 2.0          # sink.py's
TERMINAL = 16.6                                                       # top of J2 and J5: board top 11.6, terminal 5.0 high (distributor's listing of 7466004R)
POST_L = round(D.F["LINING"][5] + D.F["POST_UP"] - TERMINAL, 1)


def holes(name):
    msp = ezdxf.readfile(os.path.join(HERE, "cut", name + ".dxf")).modelspace()
    return [(e.dxf.center.x, e.dxf.center.y, round(2 * e.dxf.radius, 2)) for e in msp if e.dxf.layer == "CUT" and e.dxftype() == "CIRCLE"]


def cyl(x, y, z0, z1, d, d2=None):
    return bd.Pos(x, y, (z0 + z1) / 2) * (bd.Cylinder(d / 2, z1 - z0) if d2 is None else bd.Cone(d / 2, d2 / 2, z1 - z0))


PL = holes("sink_plate")
M4CS = [q[:2] for q in PL if q[2] == 4.5]
M3CS = [q[:2] for q in PL if q[2] == 3.4]
BARS = [q[:2] for q in PL if q[2] == 3.3 and q[1] < 20]
FEET = [(x - D.F["HEATSINK"][0], -0.4 - 6 - y) for x, y in D.F["SINK_FEET"]]    # along the fin; depth from the heatsink's own face


def heatsink():
    s = bd.Pos(LU / 2, LV / 2, -TB / 2) * bd.Box(LU, LV, TB)
    s = s.fuse(*[bd.Pos(LU / 2, 2.95 + PITCH * n, -(H + TB) / 2 + 0.1) * bd.Box(LU, FIN, H - TB + 0.2) for n in range(10)])
    s = s.cut(*[cyl(x, y, -TB - 1, 1, 3.3) for x, y in M4CS], *[cyl(x, y, -TB - 1, 1, 2.5) for x, y in M3CS], *[cyl(x, y, -3, 1, 4.5) for x, y in BARS],
              *[bd.Pos(x, 2.95, -d) * bd.Rot(90, 0, 0) * bd.Cylinder(2.25, 6) for x, d in FEET])
    return s


def sink_plate():
    s = bd.Pos(LU / 2, LV / 2, 3) * bd.Box(LU, LV, 6)
    s = s.cut(*[cyl(x, y, -1, 7, d) for x, y, d in PL])
    return s.cut(*[cyl(x, y, 3.9, 6.001, 4.5, 8.7) for x, y in M4CS], *[cyl(x, y, 4.5, 6.001, 3.4, 6.4) for x, y in M3CS])


def back_plate():
    s = bd.Pos(39.75, 13, 1) * bd.Box(79.5, 26, 2)
    q = holes("back_plate")
    return s.cut(*[cyl(x, y, -1, 3, d) for x, y, d in q], *[cyl(x, y, 0.85, 2.001, 2.7, 5.0) for x, y, d in q])


def post():
    s = bd.Cylinder(4, POST_L) - bd.Compound([bd.Pos(sx * 6.5, 0, POST_L / 2 - 2) * bd.Box(6, 12, 4.01) for sx in (-1, 1)])
    s = bd.Pos(0, 0, POST_L / 2) * s
    return s.cut(cyl(0, 0, -1, 10, 3.3), cyl(0, 0, POST_L - 12, POST_L + 1, 3.3))


def clamp_bar():
    """X, Y as seen on the face with the pockets (Z = 9.525), which looks at the transistors: from there the box's x runs to the LEFT. The older drawing in bench-sink-r1 is this part's mirror image."""
    s = bd.Pos(65.25, 12.7, 9.525 / 2) * bd.Box(130.5, 25.4, 9.525)
    return s.cut(*[cyl(u, 12.7, -1, 11, 4.5) for u in (4, 126.5)], *[cyl(BAR_X1 - q, 9.0, 2.525, 11, 9.53) for q in D.F["QX"]])


BAR_X1, BAR_Z0 = 119.5, 17.6                                          # the bar in the box: its end at the rear, its lower edge
PARTS = {"clamp_bar": clamp_bar, "heatsink_cut": heatsink, "sink_plate": sink_plate, "back_plate": back_plate, "post": post}
if __name__ == "__main__":
    f = os.path.join(HERE, "step/machined.json")
    vol = {}
    for n, make in PARTS.items():
        s = make()
        assert len(s.solids()) == 1 and s.solids()[0].is_valid, n
        vol[n] = round(s.volume)
        if "--check" not in sys.argv:
            bd.export_step(s, os.path.join(HERE, "step", n + ".step"))
    if "--check" in sys.argv:
        d = sys.argv[sys.argv.index("--check") + 1] if len(sys.argv) > 2 else os.path.join(HERE, "step")
        same = lambda p, q: abs(p.volume - q.volume) < 0.01 * abs(q.volume) ** 0.5 and abs(p.volume + q.volume - 2 * sum(s.volume for s in (p & q).solids())) < 1
        bad = [n for n, make in PARTS.items() if not os.path.exists(q := os.path.join(d, n + ".step")) or not same(bd.import_step(q), make())]      # the files themselves, not a stored number
        ok = not bad and json.load(open(f)) == vol
        print("PASS machined parts are the files on disk" if ok else f"FAIL machined parts differ or are missing: {bad} {vol}")
        sys.exit(0 if ok else 1)
    json.dump(vol, open(f, "w"), indent=1); open(f, "a").write("\n")
    print(vol, "post", POST_L, "feet", FEET)
