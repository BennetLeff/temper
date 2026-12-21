"""Write the candidate CPL: the base CPL with only the moved parts' rows rewritten from the board.
argv: candidate.kicad_pcb base-CPL.csv out-CPL.csv  (KiCad python)
For these unpolarised chip capacitors the CPL rotation is the KiCad angle and Y is negated, the
convention every ceramic capacitor row in the shipped CPL already follows."""

import sys
from pathlib import Path

import pcbnew as p

MOVED = {"C75", "C82", "C104", "C108"}
board = p.LoadBoard(sys.argv[1])
text = Path(sys.argv[2]).read_bytes().decode()
newline = "\r\n" if "\r\n" in text else "\n"
lines = text.split(newline)
assert lines[0] == "Designator,Mid X,Mid Y,Layer,Rotation"


def pose(ref):
    f = board.FindFootprintByReference(ref)
    q = f.GetPosition()
    return p.ToMM(q.x), -p.ToMM(q.y), f.GetOrientationDegrees() % 360


seen, ceramic_offsets = set(), set()
for i, line in enumerate(lines[1:], 1):
    if not line:
        continue
    ref, x, y, side, rotation = line.split(",")
    bx, by, angle = pose(ref)
    f = board.FindFootprintByReference(ref)
    if ref in MOVED:
        lines[i] = f"{ref},{bx:.6f}mm,{by:.6f}mm,{side},{angle:g}"
        seen.add(ref)
        continue
    assert abs(float(x[:-2]) - bx) < 0.001 and abs(float(y[:-2]) - by) < 0.001, f"{ref} is not where the CPL says"
    if str(f.GetFPID().GetLibItemName()).startswith("C_"):
        ceramic_offsets.add((float(rotation) - angle) % 360)
assert seen == MOVED, MOVED - seen
assert ceramic_offsets == {0.0}, ceramic_offsets
Path(sys.argv[3]).write_bytes(newline.join(lines).encode())
