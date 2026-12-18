"""Read world-coordinate shapes from the pinned tab with KiCad 10.0.4."""
import sys
import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
board = k.LoadBoard(sys.argv[1])
faces = sorted((f.GetReference(), f) for f in board.GetFootprints() if not f.IsFlipped())
assert [ref for ref, _ in faces] == ["C16", "H1", "H2", "H3", "U8"]
rows = []
for ref, fp in faces:
    for pad in fp.Pads():
        if ref.startswith("H"):
            assert pad.GetAttribute() == k.PAD_ATTRIB_NPTH
            assert pad.GetDrillSize() == k.VECTOR2I(2700000, 2700000)
            p = pad.GetPosition()
            rows.append((ref, "hole", p.x, p.y, p.x, p.y))
        else:
            assert pad.GetAttribute() == k.PAD_ATTRIB_SMD and pad.IsOnLayer(k.F_Cu)
            box = pad.GetBoundingBox()
            a, b = box.GetOrigin(), box.GetEnd()
            rows.append((ref, "pad" + pad.GetNumber() + "_" + pad.GetNetname(), a.x, a.y, b.x, b.y))
    for shape in fp.GraphicalItems():
        if shape.GetLayer() != k.F_CrtYd:
            continue
        assert shape.GetWidth() == 50000
        kind = {k.SHAPE_T_SEGMENT: "line", k.SHAPE_T_RECT: "rect"}[shape.GetShape()]
        a, b = shape.GetStart(), shape.GetEnd()
        rows.append((ref, kind, a.x, a.y, b.x, b.y))

for row in sorted(rows):
    print(*row, sep="\t")
