"""Read only KiCad edge segments and non-text footprint boxes in nm."""

import sys

import pcbnew as pcb

board = pcb.LoadBoard(sys.argv[1])
rows = []
for shape in board.GetDrawings():
    if shape.GetLayer() == pcb.Edge_Cuts:
        if shape.GetShapeStr() != "Line":
            raise ValueError("outline changed")
        a, b = shape.GetStart(), shape.GetEnd()
        rows.append(("edge", a.x, a.y, b.x, b.y))
for item in board.GetFootprints():
    box = item.GetBoundingBox(False, False)
    rows.append((item.GetReference(), box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom()))
for row in sorted(rows):
    print(*row, sep="\t")
