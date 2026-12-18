"""Pose the s57 assembly using R43's existing transform, trim and fallback rules."""

import hashlib
import json
import sys
from pathlib import Path

from build123d import Align, Box, Compound, Pos, export_step, import_step

root = Path.cwd()
assert (root / ".scratch").exists()
step, inputs = map(Path, sys.argv[1:3])
cat = json.loads(Path("catalog.json").read_text())
by = {p["name"]: p for p in cat}
parts = by["electronics_native21_components_ENVELOPE"]
anchor = import_step(by["electronics_PS3_J11_anchor"]["file"])
# Establish which solid the original catalog places in the way of the trial fin.
old = import_step(parts["file"])
collision = [
    s
    for s in old.solids()
    if s.bounding_box().max.X > 115 and s.bounding_box().max.Z > 46 and s.distance(anchor) < 0.001
]
assert len(collision) == 1
bb = collision[0].bounding_box()
old_bounds = [round(x, 3) for x in (*bb.min, *bb.max)]
assert old_bounds == [65.8, 96.4, 24.213, 118.2, 123.6, 51.713]
print("R43 original component blocking trial fin", old_bounds)

crts = json.loads((inputs / "native21-courtyards.json").read_text())
env = json.loads((inputs / "native21-envelopes.json").read_text())
assert "PS1" not in crts and env["J11"] == env["J3"] == 25 and len(env) == 14
# Keep all fourteen fallback envelopes, even the unfitted F1 location.
trim = Pos(0, 0, 523.5) * Box(1000, 1000, 1000)
solids = []
slab = []
for s in import_step(step).solids():
    b = s.bounding_box()
    w = Pos(-141, 236, 26) * s
    if b.size.X > 280 and b.size.Y > 180 and b.size.Z < 2:
        slab.append(w)
    elif b.min.Z < -2.500001:
        solids.extend((w & trim).solids())
    else:
        solids.append(w)
assert len(slab) == 1 and len(solids) == 412
for ref, height in env.items():
    x0, y0, x1, y1 = crts[ref]
    solids.append(
        Pos(x0 - 141, 236 - y1, 27.6) * Box(x1 - x0, y1 - y0, height, align=(Align.MIN,) * 3)
    )
for row, objects in ((parts, solids), (by["electronics_native21_board"], slab)):
    path = Path(row["file"])
    assert path.resolve().is_relative_to(root / "STEP/parts") and not path.is_symlink()
    assert export_step(Compound(objects), path)
    assembly = import_step(path)
    assert len(assembly.solids()) == len(objects)
    bb = assembly.bounding_box()
    row.update(
        bbox=[round(x, 4) for x in (*bb.min, *bb.max)],
        volume_mm3=assembly.volume,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        evidence="Trial s57 populated geometry",
    )
    print(row["name"], len(objects), "solids, fin distance", round(assembly.distance(anchor), 3))
Path("catalog.json").write_text(json.dumps(cat))
