#!/usr/bin/env python3
"""Turns KiCad's STEP of a board into the light copy box.py reads: the board itself and every part over 4 mm in some direction.
board3d.py <board.step> <out.brep>    The STEP: kicad-cli pcb export step --subst-models -f -o x.step x.kicad_pcb, with the project's models3d folders in reach."""
import sys
import build123d as bd
s = bd.import_step(sys.argv[1]).solids()
keep = []
for q in s:
    b = q.bounding_box()
    if max(b.size.X, b.size.Y, b.size.Z) > 4:
        keep.append(q)
bd.export_brep(bd.Compound(keep), sys.argv[2])
b = bd.Compound(keep).bounding_box()
print(sys.argv[2], f"{len(keep)} of {len(s)} solids", [round(v, 1) for v in (*b.min, *b.max)])
