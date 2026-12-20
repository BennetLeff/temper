"""KiCad footprint extents and drill centers. Coordinates relative to pin 1 or library origin."""
import sys
from pathlib import Path

import pcbnew as p

for path in map(Path, sys.argv[1:]):
    fp = p.FootprintLoad(str(path.parent.absolute()), path.stem)
    assert fp
    bb = fp.GetBoundingBox(False, False)
    print("B", path.stem, *[v / 1e6 for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())])
    for pad in fp.Pads():
        if pad.GetDrillSize().x:
            at = pad.GetPosition()
            print("P", pad.GetNumber() or "-", at.x / 1e6, at.y / 1e6, pad.GetDrillSize().x / 1e6)
