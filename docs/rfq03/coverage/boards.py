"""Read-only KiCad transport for each independently pinned board."""

import json
import sys
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
assert len(sys.argv) == 6
jobs = {}
for i, job in enumerate(("r8", "ui", "tab", "s57", "stage15b"), 1):
    board = k.LoadBoard(str(Path(sys.argv[i]).resolve()))
    refs = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        assert ref and ref not in refs
        pads = []
        for pad in fp.Pads():
            at = pad.GetPosition()
            pads.append([pad.GetNumber(), pad.GetNetname(), at.x / 1e6, at.y / 1e6])
        refs[ref] = {
            "value": fp.GetValue(),
            "package": str(fp.GetFPID().GetLibItemName()),
            "face": "Bottom" if fp.IsFlipped() else "Top",
            "angle": fp.GetOrientationDegrees(),
            "models": [Path(model.m_Filename).name for model in fp.Models()],
            "dnp": bool(fp.IsDNP()),
            "excluded": bool(fp.IsExcludedFromBOM()),
            "pads": sorted(pads),
        }
    holes = []
    for d in board.GetDrawings():
        if (
            d.GetLayer() == k.Edge_Cuts
            and isinstance(d, k.PCB_SHAPE)
            and d.GetShape() == k.SHAPE_T_CIRCLE
        ):
            centre = d.GetCenter()
            holes.append([centre.x / 1e6, centre.y / 1e6, d.GetRadius() / 1e6])
    jobs[job] = {"refs": refs, "holes": sorted(holes)}
json.dump(jobs, sys.stdout, sort_keys=True)
