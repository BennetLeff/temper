"""Small KiCad transport for the s57 source replay and the two pad inventories."""
from pathlib import Path
import sys

import pcbnew as k

action, board_path, destination = sys.argv[1:]
assert k.GetBuildVersion() == "10.0.4"
path = Path(board_path).resolve()
if action == "fill":
    assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
board = k.LoadBoard(str(path))
if action == "pads":
    rows = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            p = pad.GetPosition()
            rows.append((fp.GetReference(), fp.GetValue(), pad.GetNumber(), pad.GetNetname(), p.x, p.y))
    with open(destination, "w", encoding="utf-8") as stream:
        for row in sorted(rows):
            print(*row, sep="\t", file=stream)
else:
    zones = [z for z in board.Zones() if not z.GetIsRuleArea()]
    assert len(zones) == 48
    if action == "clear":
        for zone in zones:
            zone.UnFill()
    else:
        assert action == "fill"
        assert board.BuildConnectivity()
        board.GetConnectivity().RecalculateRatsnest()
        filler = k.ZONE_FILLER(board)
        assert filler.Fill(board.Zones())
        assert board.BuildConnectivity()
        graph = board.GetConnectivity()
        graph.RecalculateRatsnest()
        assert graph.GetUnconnectedCount(False) == 0
    assert k.SaveBoard(str(Path(destination).resolve()), board)
