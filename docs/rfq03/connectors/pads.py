"""Transport actual plated-hole centres in the board frame. Units are nanometres."""

import sys
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
board = k.LoadBoard(str(Path(sys.argv[1]).resolve()))
with open(sys.argv[2], "w") as stream:
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        if fp.GetReference() not in ("J11", "J3", "F2", "PS1", "PS2", "F1"):
            continue
        for pad in sorted(fp.Pads(), key=lambda p: p.GetNumber()):
            p, d = pad.GetPosition(), pad.GetDrillSize()
            print(
                fp.GetReference(),
                pad.GetNumber(),
                pad.GetNetname(),
                p.x,
                p.y,
                d.x,
                d.y,
                fp.GetOrientationDegrees(),
                fp.GetValue(),
                sep="\t",
                file=stream,
            )
