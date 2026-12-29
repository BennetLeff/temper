#!/usr/bin/env python3
"""Turns KiCad's STEP of a board into the light copy box.py reads: the board itself and every part over 4 mm in some direction.
board3d.py <board.step> <out.brep> [x.kicad_pcb]    The STEP: kicad-cli pcb export step --subst-models -f -o x.step x.kicad_pcb, with the project's models3d folders in reach;
for the panel also --no-dnp, for its socket J12 is not fitted and would stand out over the edge.
With the board file named, board3d/from.json notes which board the copy was made from; box.py fails when that board has changed since."""
import hashlib, json, os, sys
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
if len(sys.argv) > 3:
    d = os.path.dirname(os.path.abspath(sys.argv[2])); note = os.path.join(d, "from.json"); sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
    old = json.load(open(note)) if os.path.exists(note) else {}
    old[os.path.basename(sys.argv[2])] = {"board": os.path.relpath(os.path.abspath(sys.argv[3]), os.path.join(d, "..", "..")), "board_sha256": sha(sys.argv[3]), "copy_sha256": sha(sys.argv[2])}
    open(note, "w").write(json.dumps(old, indent=1, sort_keys=True) + "\n")
