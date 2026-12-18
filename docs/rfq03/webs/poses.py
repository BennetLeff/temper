"""Export board-space component poses from the quoted and disposable projects for the Rust comparison."""

import sys
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
for job, folder in (("R8", Path(sys.argv[1]) / "R8"), ("j7", Path(sys.argv[1]) / "j7"),
                    ("combined", Path(sys.argv[2]) / "balanced"),
                    ("rear", Path(sys.argv[3]) / "balanced")):
    b = k.LoadBoard(str((folder / "controller.kicad_pcb").resolve()))
    for f in b.GetFootprints():
        p = f.GetPosition()
        print(
            job, f.GetReference(), p.x, p.y, f.GetOrientationDegrees(), int(f.IsFlipped()), sep="\t"
        )
