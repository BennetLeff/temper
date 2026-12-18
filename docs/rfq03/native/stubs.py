"""KiCad adapter. Remove only the reported stage15b segments in a disposable in-memory board."""

import json
import sys
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
assert k.GetSettingsManager().LoadProject(str(Path("section.kicad_pro").resolve()), True)
board = k.LoadBoard(str(Path("section.kicad_pcb").resolve()))
report = json.loads(Path(sys.argv[1]).read_text())
ids = {v["items"][0]["uuid"] for v in report["violations"] if v["type"] == "track_dangling"}
assert len(ids) == 11


def opens():
    assert board.BuildConnectivity()
    graph = board.GetConnectivity()
    graph.RecalculateRatsnest()
    return graph.GetUnconnectedCount(False)


print("Original unconnected", opens())
segments = [t for t in board.GetTracks() if t.m_Uuid.AsString() in ids]
assert len(segments) == 11
for t in sorted(segments, key=lambda s: s.GetNetname()):
    assert t.GetClass() == "PCB_TRACK"
    start, end = t.GetStart(), t.GetEnd()
    print(t.GetNetname(), board.GetLayerName(t.GetLayer()), k.ToMM(start.x), k.ToMM(start.y),
          k.ToMM(end.x), k.ToMM(end.y), k.ToMM(t.GetWidth()), t.m_Uuid.AsString())
    board.Remove(t)
print("Unconnected without the 11 segments, saved fill", opens())
for zone in board.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
filler = k.ZONE_FILLER(board)
assert filler.Fill(board.Zones())
print("Unconnected without the 11 segments, new fill", opens())
assert k.SaveBoard(str(Path("test", "section.kicad_pcb").resolve()), board)
