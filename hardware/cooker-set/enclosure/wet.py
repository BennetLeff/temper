#!/usr/bin/env python3
"""The finished parts against what spill.py assumes: ~/.local/share/temper/cadenv/bin/python wet.py [--prove] (about 30 s). Solids and files are measured, no water is.
1. The rail, from the STEP files that go to the printer: is it as high as dims.py's rail_top() says, everywhere, and is there no straight way through its joints?
2. Water on the jet plate, past a leaking glass: is the plate's edge closed all round, and does the floor of its two outlets run on to the outside of the wall without a gap? Gaps up to 0.5 count as filled with silicone.
3. The tray: is every hole through the shield inside the skirt either a drain or under a closed nut on a washer? Are the drains open from top to bottom?
4. Below each overflow: does the wall stand back under the hem?
--prove puts in one fault after another (FAULTS) and passes only if each is found by the check meant for it. Exit 1 on any FAIL."""
import contextlib, io, os, sys
sys.dont_write_bytecode = True
import build123d as bd, ezdxf
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union
import box as M, dims as D
from dims import F, OUT, TOP, DZ, PLATE, X0, X1, Y0, Y1

# fault: (part it is in, what the check that must find it says)
FAULTS = {"rail": (1, "rail as high as"), "joint": (1, "no straight way"), "sill": (2, "rear outlet"), "corner": (2, "0.3 above the plate"), "nut": (3, "closed nut"), "pipe": (3, "open from the shield"), "drip": (4, "the hem hangs")}
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


def section(parts, z):
    """All solids cut at height z, as flat shapes in (x, y)."""
    out = []
    for s in parts:
        for q in s.solids():
            b = q.bounding_box()
            if b.min.Z < z < b.max.Z:
                cut = bd.section(q, section_by=bd.Plane.XY.offset(z))
                for f in cut.faces():
                    ring = lambda w: [(p.Y, p.X) for e in w.order_edges() for p in ([e @ 0] if e.geom_type == bd.GeomType.LINE else [e @ (k / 60) for k in range(60)])]
                    out.append(Polygon(ring(f.outer_wire()), [ring(w) for w in f.inner_wires()]).buffer(0))
    return unary_union(out)


ALL, C, SEAL = M.printed(), M.custom(), M.seals()
RAILS = [f"rail_{a}_{b}" for a in ("left", "right") for b in ("front", "rear")]
FILES = [bd.import_step(os.path.join(D.HERE, "step", n + ".step")) for n in RAILS]


def run(BREAK, only=0):
    P, S, rails = dict(ALL), dict(SEAL), list(FILES)
    if only in (0, 1):
        print("1. The rail, from step/rail_*.step")
        off = [n for n, r in zip(RAILS, FILES) if abs(r.volume - P[n].volume) > 1]
        check(not off, "the files are box.py's present parts" + "".join(": " + n for n in off))
        if BREAK == "rail":
            rails.append(M.B(200, 230, OUT[3] - 3, OUT[3], TOP, TOP + 7))                       # the right side as high as it was
        jx = D.RAIL_JOINT["front"]
        if BREAK == "joint":
            rails = [r - M.B(OUT[0] - 1, OUT[0] + 7, jx - 0.1, jx + 0.1, TOP - 0.1, TOP + 9) - M.B(OUT[0] - 1, OUT[0] + 7, jx - 4.2, jx - 3.8, TOP - 0.1, TOP + 9) for r in rails]
        cut = {h: section(rails, TOP + h) for h in (0.3, 3.0, 6.7)}
        wrong, n, through = [], 0, []
        for side, (a, b) in {"front": (OUT[2] + 9, OUT[3] - 9), "rear": (OUT[2] + 9, OUT[3] - 9), "left": (OUT[0] + 9, OUT[1] - 9), "right": (OUT[0] + 9, OUT[1] - 9)}.items():
            t = D.RAIL_T[side]
            at = {"front": lambda s, d: (OUT[0] + t - d, s), "rear": lambda s, d: (OUT[1] - t + d, s), "left": lambda s, d: (s, OUT[2] + t - d), "right": lambda s, d: (s, OUT[3] - t + d)}[side]
            ends = [e for q in D.OVERFLOW.get(side, []) for e in q]
            for k in range(int(b - a) + 1):
                s = a + k
                if min([abs(s - e) for e in ends] + [abs(s - D.RAIL_JOINT[side] - g) for g in (-4, 4)]) < 0.6:
                    continue
                want = D.rail_top(side, s); n += 1
                got = max([h for h, q in cut.items() if any(q.contains(Point(at(s, d))) for d in (0.7, t / 2, t - 0.5))] + [0.0])
                if (got > 0) != (want > 0) or (want > 0 and got < want - 0.4):
                    wrong.append(f"{side} at {s:.0f}: {got:.1f}, {want:.0f} wanted")
            j = D.RAIL_JOINT[side]
            for k in range(-120, 121):                                                            # looking straight across: something solid on every line
                s = j + k / 20
                across = LineString([at(s, 0.05), at(s, t - 0.05)])
                if not all(q.intersects(across) for q in cut.values()):
                    through.append(side); break
        check(not wrong, f"rail as high as rail_top() says at {n} places" + "".join("; " + w for w in wrong[:4]) + (f" and {len(wrong) - 4} more" if len(wrong) > 4 else ""))
        check(not through, "no straight way through the four joints" + "".join("; " + w for w in through))
    if only in (0, 2):
        print("2. Water on the jet plate")
        ring_ = [n for n in P if n.startswith(("bar_", "spacer_", "wall_"))] + ["air_duct", "rear_sill"]
        if BREAK == "corner":
            P["bar_right"] = P["bar_right"] - M.B(20, 33.5, 270, 290, 80, 100)                    # as short as it was
        if BREAK == "sill":
            ring_.remove("rear_sill"); S["rear_foam"] = S["rear_foam"] - M.B(300, 313, 0, 200, 80, 90)
        dam = [P[n] for n in ring_] + [S["rear_foam"], S["side_foam"]] + [M.bar_shims()] + [M.C(*q, PLATE - 3, PLATE + 8, 2.3) for q in D.HANG]      # the last: nylon screws
        start = Point(294, 60)
        edge = {"front edge": Point(13.3, 100), "right edge": Point(150, 285.5), "left edge, front part": Point(70, 8.1), "left rear corner": Point(303, 5), "right rear corner": Point(303, 281), "gap at the rear wall": Point(310.8, 100), "beside the rear outlet": Point(310.8, 196), "beside the left outlet": Point(100, -30), "behind the left outlet": Point(270, -30)}
        domain = rect(OUT[0] + 0.3, OUT[2] + 0.3, OUT[1] - 0.3, OUT[3] - 0.3)        # the box with its walls, not the room outside, or water would come back in by the mains inlet's hole
        for h in (0.3, 1.0, 1.6, 2.5, 4.0, 6.5):
            free = domain.difference(section(dam, PLATE + h).buffer(0.25, join_style=2))
            lake = next(g for g in getattr(free, "geoms", [free]) if g.contains(start))
            low = h < F["SILL"]
            got = [n for n, q in edge.items() if lake.contains(q) and (low or n != "gap at the rear wall")]
            if low:
                got += [n for n, q in {"the rear outlet": rect(299.4, 11, X1, 189), "the left outlet": rect(141, Y0, 252, 7)}.items() if lake.intersects(q)]
            check(not got, f"{h} above the plate: " + ("closed all round" if low else "the only ways out are the two outlets in the walls") + ("; but it also reaches: " + ", ".join(got) if got else ""))
        under = section(dam + [C["jet_plate"]], PLATE + F["SILL"] - 0.1).buffer(0.25, join_style=2)
        for what, floor in (("rear", rect(299.6, 10.2, OUT[1] - 0.5, 189.8)), ("left", rect(140.2, OUT[2] + 0.5, 252.8, 8.4))):
            bare = floor.difference(under).buffer(-0.05)
            check(bare.area < 1, f"{what} outlet: its floor, {F['SILL']} above the plate, runs on through the wall ({bare.area:.0f} mm2 open" + (f", {', '.join(f'{v:.1f}' for v in bare.bounds)}" if bare.area >= 1 else "") + ")")
        msp = ezdxf.readfile(os.path.join(D.HERE, "cut/jet_plate.dxf")).modelspace()
        holes = [(e.dxf.center.x, -e.dxf.center.y, e.dxf.radius) for e in msp if e.dxf.layer == "CUT" and e.dxftype() == "CIRCLE"]
        lid = section(dam, PLATE + 0.5)
        loose = [h for h in holes if not D.in_skirt(h[:2], 1.2 + h[2]) and not lid.covers(Point(h[:2]).buffer(h[2] + 1).difference(Point(h[:2]).buffer(h[2] + 0.1)))]
        check(not loose, f"of the jet plate's {len(holes)} round holes {sum(D.in_skirt(h[:2], 1.2 + h[2]) for h in holes)} open over the tray, inside the skirt; each other one is under a bar, a spacer or the sill" + "".join(f"; not {h[0]:.0f}, {h[1]:.0f}" for h in loose))
    if only in (0, 3):
        print("3. The tray")
        msp = ezdxf.readfile(os.path.join(D.HERE, "cut/shield.dxf")).modelspace()
        fast = [(e.dxf.center.x, -e.dxf.center.y, e.dxf.radius) for e in msp if e.dxf.layer == "CUT" and e.dxftype() == "CIRCLE"]
        fast = [h for h in fast if D.in_skirt(h[:2], -h[2])]
        c = F["COVER"]
        nuts = [S["tray_stacks"], S["tray_posts"]]
        if BREAK == "nut":
            nuts = [s - bd.Compound([M.C(*h[:2], 60, 80, 1.6) for h in fast]) for s in nuts]
        bad = []
        for x, y, r in fast:
            z = 65 + (1.6 if c[0] < x < c[1] and c[2] < y < c[3] else 0)
            seat, dome = section(nuts, z + 0.5), section(nuts, z + 6.5)
            if not seat.covers(Point(x, y).buffer(r + 1.2).difference(Point(x, y).buffer(r - 0.2))) or not dome.covers(Point(x, y).buffer(1)):
                bad.append(f"{x:.0f}, {y:.0f}")
        check(len(fast) == 6 and not bad, f"{len(fast)} fasteners go through the shield where water can stand; each has a closed nut on a washer" + "".join("; not " + b for b in bad))
        pipes = [P[f"drain_pipe_{i + 1}"] for i in range(len(D.DRAINS))]
        if BREAK == "pipe":
            pipes[1] = pipes[1] + M.C(*D.DRAINS[1], -2, 0, 6)
        z0 = [p.bounding_box().min.Z for p in pipes]
        shut = [i for i, (p, q) in enumerate(zip(pipes, D.DRAINS)) if any(section([p], z).buffer(-0.01).intersects(Point(q).buffer(D.PIPE["nozzle"] / 2 - 0.1)) for z in (-6.1, -5, -3, -1, 0.5, 3, 5.7, 6, 20, 40, 60, 63.6, 64, 64.5))]
        want = [abs(z - D.PIPE["end"]) > 0.05 for z in z0]
        check(not shut and not any(want), f"three pipes are open from the shield to {min(-z - F['BASE'] for z in z0):.1f} under the base" + "".join(f"; not the one at {D.DRAINS[i][0]:.0f}, {D.DRAINS[i][1]:.0f}" for i in shut))
        tops = [section([p], 63.5 + D.PIPE["rim"] - 0.02).bounds for p in pipes]
        check(all(p.bounding_box().max.Z <= 65 for p in pipes) and all(b for b in tops), "their flanges lie no higher than the shield's face")
        base = section([C["base"]], -1.6)
        gap = min(base.distance(section([p], z)) for p in pipes for z in (-3.1, -1.6, -0.1))
        check(gap >= 0.8, f"they stand {gap:.1f} clear in the base's holes")
        near = min(section(pipes, 11).distance(rect(0, 0, 290, 190)), section(pipes, 11).distance(rect(-25, 207, 181, 283)))
        check(near >= 1.8, f"and {near:.1f} beside the nearest board; 1.8 wanted. Their wall is {D.PIPE['wall']} of nylon")
    if only in (0, 4):
        print("4. Below the overflows")
        walls = [P[n] for n in P if n.startswith("wall_")]
        z = DZ - D.DEEP_HEM - 1.2
        if BREAK == "drip":
            walls = walls + [M.B(OUT[0], OUT[1], OUT[3] - 1, OUT[3], z - 1, z + 1)]
        face, hem = section(walls, z), section(rails, DZ - D.DEEP_HEM + 0.3)
        miss = []
        for side, spans in D.OVERFLOW.items():
            for a, b in spans:
                for k in range(int((b - a) / 4) + 1):
                    s = a + 4 * k
                    at = lambda d: {"rear": (OUT[1] - d, s), "left": (s, OUT[2] + d), "right": (s, OUT[3] - d)}[side]
                    if face.intersects(Point(at(0.5)).buffer(0.3)) or not hem.contains(Point(at(0.8))):
                        miss.append(f"{side} at {s:.0f}")
        check(not miss, f"the hem hangs {D.DEEP_HEM:.0f} over the wall there and the wall's face starts {D.DRIP} lower" + "".join("; not " + m for m in miss[:3]))


if "--prove" in sys.argv:
    missed = []
    for what, (part, says) in FAULTS.items():
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            run(what, part)
        hit = [q for q in text.getvalue().split("\n") if q.startswith("FAIL") and says in q]
        print(f"{what}: " + (hit[0][:170] if hit else "NOT FOUND"))
        missed += [] if hit else [what]
    print("PASS every planted fault is found" if not missed else "FAIL missed: " + ", ".join(missed))
    sys.exit(1 if missed else 0)
run("")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
