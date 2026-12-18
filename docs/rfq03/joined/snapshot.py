"""Serialize the four geometry inventories directly from KiCad by UUID."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
api = runpy.run_path("adapters/items.py")
for case in ("register", "maskfit", "rescue", "joined"):
    root = Path("..", case, "balanced")
    assert (root / ".scratch").is_file()
    board = k.LoadBoard(str((root / "controller.kicad_pcb").resolve()))
    parts, pads = api["fixed"](board)
    routes = api["inventory"](board)
    vias = {api["uid"](v) for v in board.GetTracks() if isinstance(v, k.PCB_VIA)}
    assert len(vias) == 1328
    assert len(parts) == len(board.GetFootprints())
    assert len(routes) == len(board.GetTracks()) == 7022
    assert len(pads) == len(list(board.GetPads())) == 1078
    with Path(case + ".items").open("w") as out:
        for kind, values in (("part", parts), ("pad", pads), ("route", routes)):
            for uid, state in sorted(values.items()):
                print("via" if uid in vias else kind, uid, repr(state), sep="\t", file=out)
