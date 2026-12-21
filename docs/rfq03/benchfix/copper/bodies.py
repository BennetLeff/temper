"""L1 body against its neighbours. argv: board (KiCad python). Gaps are between axis-aligned boxes:
the F.Fab drawing (the body) and the courtyard. L1's body is 45 x 25 mm max; the base is 25 +/-0.5,
so a 25.5 mm deep box is also reported."""

import math
import sys

import pcbnew as p

board = p.LoadBoard(sys.argv[1])
mm = p.ToMM


def box(ref, layer):
    f = board.FindFootprintByReference(ref)
    if layer == p.F_CrtYd:
        bb = f.GetCourtyard(layer).BBox()
        return mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
    xs, ys = [], []
    for g in f.GraphicalItems():
        if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == layer:
            bb = g.GetBoundingBox()
            half = mm(g.GetWidth()) / 2
            xs += [mm(bb.GetLeft()) + half, mm(bb.GetRight()) - half]
            ys += [mm(bb.GetTop()) + half, mm(bb.GetBottom()) - half]
    return min(xs), min(ys), max(xs), max(ys)


def gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2], 0)
    dy = max(b[1] - a[3], a[1] - b[3], 0)
    return math.hypot(dx, dy)


body = box("L1", p.F_Fab)
wide = (body[0], body[1] - 0.25, body[2], body[3] + 0.25)
print("L1 body x %.2f..%.2f y %.2f..%.2f" % (body[0], body[2], body[1], body[3]))
pads = [q.GetPosition() for q in board.FindFootprintByReference("L1").Pads()]
centre = (sum(mm(q.x) for q in pads) / 4, sum(mm(q.y) for q in pads) / 4)
print("pin centre %.2f,%.2f body centre %.2f,%.2f" % (*centre, (body[0] + body[2]) / 2, (body[1] + body[3]) / 2))
for ref in ("C5", "C1", "C2", "RV1"):
    print(
        "%s\tbody gap %.2f mm\tto 25.5 mm base %.2f mm\tcourtyard gap %.2f mm"
        % (ref, gap(body, box(ref, p.F_Fab)), gap(wide, box(ref, p.F_Fab)), gap(box("L1", p.F_CrtYd), box(ref, p.F_CrtYd)))
    )
