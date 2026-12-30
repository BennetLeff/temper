#!/usr/bin/env python3
"""Turns KiCad's STEP of a board into the light copy box.py reads: the board itself and every part over 4 mm in some direction.
board3d.py <board.step> <out.brep> [x.kicad_pcb]    The STEP: kicad-cli pcb export step --subst-models -f -o x.step x.kicad_pcb, with the project's models3d folders in reach: zapote/power-stage-120v/models3d and ../power-s59/models3d together beside the board's folder;
for the panel also --no-dnp, for its socket J12 is not fitted and would stand out over the edge.
With the board file named, board3d/from.json notes which board the copy was made from; box.py fails when that board has changed since."""
import hashlib, json, math, os, re, sys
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
if len(sys.argv) > 3:                                    # every part that has a model of the project's own must be in the STEP: KiCad leaves out a file it does not find and says it only in passing
    t = open(sys.argv[3]).read(); boxes = [q.bounding_box() for q in s if max(q.bounding_box().size.X, q.bounding_box().size.Y) < 150]; none = []
    num = lambda m: [float(v) for v in m.split()]
    for f in re.split(r"\n\t\(footprint ", t)[1:]:
        f = f.split("\n\t)\n")[0]
        if "/models3d/" not in f: continue
        x, y, *r = num(re.search(r"\n\t\t\(at ([^)]+)\)", f)[1]); r = math.radians(r[0] if r else 0)
        p = [num(v)[:2] for v in re.findall(r"\n\t\t\(pad [^\n]*\n\t\t\t\(at ([^)]+)\)", f)]; u, v = (sum(q[k] for q in p) / len(p) for k in (0, 1))
        x, y = x + u * math.cos(r) + v * math.sin(r), -(y - u * math.sin(r) + v * math.cos(r))                # the middle of its pads, y up as in the STEP
        if not any(b.min.X < x < b.max.X and b.min.Y < y < b.max.Y for b in boxes): none.append(re.search(r'"Reference" "([^"]+)"', f)[1])
    if none: sys.exit(f"FAIL no body in the STEP for {', '.join(none)}: put the models3d folders beside the board (zapote/power-stage-120v/models3d and the board's own)")
    d = os.path.dirname(os.path.abspath(sys.argv[2])); note = os.path.join(d, "from.json"); sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
    old = json.load(open(note)) if os.path.exists(note) else {}
    old[os.path.basename(sys.argv[2])] = {"board": os.path.relpath(os.path.abspath(sys.argv[3]), os.path.join(d, "..", "..")), "board_sha256": sha(sys.argv[3]), "copy_sha256": sha(sys.argv[2])}
    open(note, "w").write(json.dumps(old, indent=1, sort_keys=True) + "\n")
