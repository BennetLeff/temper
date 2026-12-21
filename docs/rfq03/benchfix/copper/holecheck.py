"""Every enlarged or questioned through-hole: fit, annular ring and other-net copper around the hole
on all four layers. argv: before.kicad_pcb after.kicad_pcb   (KiCad python). Exit 1 on a failure.

Fab tolerance on a finished plated hole: +0.13/-0.08 mm. Ring floor: 0.254 mm (JLC 2 oz).
Hole-to-other-copper floor: 0.25 mm (project min_hole_clearance), measured from the largest hole."""

import math
import sys

import pcbnew as p

PLUS, MINUS, RING, CLEAR = 0.13, 0.08, 0.254, 0.25
# Largest lead cross-section diagonal in mm, and where it comes from.
LEAD = {
    "Q2": (math.hypot(1.40, 0.89), "Infineon IPW65R018CFD7 p.12: b 1.40 x c 0.89 max"),
    "Q3": None, "Q5": None, "Q6": None,
    "J1": (math.hypot(0.9, 0.9), "Phoenix 1711725: pin 0.9 x 0.9"),
    "J6": (math.hypot(1.1, 0.8), "Phoenix 1704004: pin 1.1 x 0.8"),
    "J12": (math.hypot(0.64, 0.64), "JST XH p.5: post 0.64 square"),
    "L1": (2.1, "TDK B82726S22*3A020 p.3: lead 2.0 +/-0.1"),
    "U70": (0.813, "Murata OKI-78SR p.15: pin 0.030 +/-0.002 in"),
    "PS1": (1.04, "Mean Well MPM-20 p.4: pin dia 1.04"),
    "PS2": (1.04, "Mean Well MPM-30 p.4: pin dia 1.04"),
}
for ref in ("Q3", "Q5", "Q6"):
    LEAD[ref] = LEAD["Q2"]
LAYERS = [(p.F_Cu, "F"), (p.In1_Cu, "In1"), (p.In2_Cu, "In2"), (p.B_Cu, "B")]
M = p.ToMM


def rings(polyset):
    out = []
    for i in range(polyset.OutlineCount()):
        chains = [polyset.Outline(i)] + [polyset.Hole(i, h) for h in range(polyset.HoleCount(i))]
        out.append([[(M(c.CPoint(k).x), M(c.CPoint(k).y)) for k in range(c.PointCount())] for c in chains])
    return out


def segment(c, a, b):
    (x, y), (x0, y0), (x1, y1) = c, a, b
    dx, dy = x1 - x0, y1 - y0
    n = dx * dx + dy * dy
    t = 0 if n == 0 else max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / n))
    return math.hypot(x - x0 - t * dx, y - y0 - t * dy)


def distance(c, polygon):
    """Distance from a point to a filled polygon with holes; 0 inside."""
    best, inside = math.inf, False
    for chain in polygon:
        for a, b in zip(chain, chain[1:] + chain[:1]):
            best = min(best, segment(c, a, b))
            if (a[1] > c[1]) != (b[1] > c[1]) and c[0] < a[0] + (c[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
                inside = not inside
    return 0.0 if inside else best


def copper(board):
    """[(layer name, net, kind, shape)] for all copper."""
    items = []
    for f in board.GetFootprints():
        for q in f.Pads():
            for layer, name in LAYERS:
                if q.IsOnLayer(layer) and q.GetAttribute() != p.PAD_ATTRIB_NPTH:
                    s = p.SHAPE_POLY_SET()
                    q.TransformShapeToPolygon(s, layer, 0, 2000, p.ERROR_OUTSIDE)
                    items.extend((name, q.GetNetname(), "poly", poly) for poly in rings(s))
    for t in board.GetTracks():
        if t.Type() == p.PCB_VIA_T:
            c = (M(t.GetPosition().x), M(t.GetPosition().y))
            items.extend((name, t.GetNetname(), "disc", (c, c, M(t.GetWidth(layer)) / 2)) for layer, name in LAYERS)
        else:
            assert t.GetClass() == "PCB_TRACK", t.GetClass()
            a, b = (M(t.GetStart().x), M(t.GetStart().y)), (M(t.GetEnd().x), M(t.GetEnd().y))
            name = dict(LAYERS)[t.GetLayer()]
            items.append((name, t.GetNetname(), "disc", (a, b, M(t.GetWidth()) / 2)))
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        for layer, name in LAYERS:
            if z.IsOnLayer(layer):
                items.extend((name, z.GetNetname(), "poly", poly) for poly in rings(z.GetFilledPolysList(layer)))
    return items


def pads(board):
    out = {}
    for ref in LEAD:
        f = board.FindFootprintByReference(ref)
        for q in f.Pads():
            if q.GetNumber():
                out[ref, q.GetNumber()] = q
    return out


before, after = p.LoadBoard(sys.argv[1]), p.LoadBoard(sys.argv[2])
items = copper(after)
old = pads(before)
failed = []
print("ref.pad\tpad\thole before\thole after\tlead\tplay at min hole (diametral)\tring nom\tring at max hole\t"
      "nearest other-net copper from max hole edge F/In1/In2/B")
for (ref, number), q in sorted(pads(after).items()):
    c = (M(q.GetPosition().x), M(q.GetPosition().y))
    sx, sy = M(q.GetSize().x), M(q.GetSize().y)
    h0, h = M(old[ref, number].GetDrillSize().x), M(q.GetDrillSize().x)
    lead = LEAD[ref][0]
    play = h - MINUS - lead
    nominal, worst = (min(sx, sy) - h) / 2, (min(sx, sy) - h - PLUS) / 2
    near = []
    for layer, name in LAYERS:
        assert q.IsOnLayer(layer), (ref, number, name)
        best = math.inf
        for lname, net, kind, shape in items:
            if lname != name or net == q.GetNetname():
                continue
            if kind == "disc":
                a, b, r = shape
                d = segment(c, a, b) - r
            else:
                if min(x for x, _ in shape[0]) > c[0] + 12 or max(x for x, _ in shape[0]) < c[0] - 12:
                    continue
                d = distance(c, shape)
            best = min(best, d)
        near.append(best - (h + PLUS) / 2)
    if (M(old[ref, number].GetSize().x), M(old[ref, number].GetSize().y)) != (sx, sy):
        failed.append(f"{ref}.{number} pad size changed")
    if play < 0:
        failed.append(f"{ref}.{number} lead does not fit the smallest hole")
    if nominal < RING or (h != h0 and worst < RING):
        failed.append(f"{ref}.{number} ring {nominal:.3f}/{worst:.3f}")
    if min(near) < CLEAR:
        failed.append(f"{ref}.{number} copper {min(near):.3f} from hole")
    print(f"{ref}.{number}\t{sx:g}x{sy:g}\t{h0:g}\t{h:g}\t{lead:.3f}\t{play:.3f}\t{nominal:.3f}\t{worst:.3f}\t"
          + "/".join(">12" if v == math.inf else f"{v:.2f}" for v in near))
for line in failed:
    print("FAIL", line)
sys.exit(1 if failed else 0)
