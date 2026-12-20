"""Refill copper in the isolated KiCad placement study."""

from pathlib import Path

import pcbnew as p

if not Path(".review").is_file() or not __debug__:
    raise SystemExit("Require isolated review directory and enabled assertions")
p.KIID.SeedGenerator(807)
board = Path("section.kicad_pcb").absolute()
assert p.GetSettingsManager().LoadProject(str(board.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(board))
assert b.BuildConnectivity()
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert p.ZONE_FILLER(b).Fill(b.Zones())
assert b.BuildConnectivity()
graph = b.GetConnectivity()
graph.RecalculateRatsnest()
print("unconnected", graph.GetUnconnectedCount(False))
assert p.SaveBoard(str(board), b)
