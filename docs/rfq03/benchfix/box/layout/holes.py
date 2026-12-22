"""No via hole may open into a solder pad. Usage: KiCad's python3 holes.py board.kicad_pcb"""
import math, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = 1e6; low = (9, "")
pads = [(p.GetBoundingBox(), f.GetReference() + "." + p.GetNumber()) for f in b.GetFootprints() for p in f.Pads() if p.GetDrillSizeX() == 0]
for v in b.GetTracks():
    if v.GetClass() != "PCB_VIA": continue
    x, y, r = v.GetPosition().x, v.GetPosition().y, v.GetDrillValue() / 2
    for q, n in pads:
        dx, dy = max(q.GetLeft() - x, 0, x - q.GetRight()), max(q.GetTop() - y, 0, y - q.GetBottom())
        if dx < mm and dy < mm: low = min(low, ((math.hypot(dx, dy) - r) / mm, n))
ok = bool(pads) and low[0] >= 0.06  # the mask opening reaches 0.05 mm past the pad
print("PASS" if ok else "FAIL", f"via holes: nearest to a solder pad is {low[0]:.3f} mm, at {low[1]}"); sys.exit(not ok)
