"""Call KiCad's endpoint test and connectivity engine on an in-memory copy only."""
from pathlib import Path

import pcbnew as p

assert __debug__ and Path(".review").is_file()
assert p.GetSettingsManager().LoadProject(str(Path("section.kicad_pro").absolute()))
board = p.LoadBoard(str(Path("section.kicad_pcb").absolute()))


def inspect(stage):
    assert board.BuildConnectivity()
    graph = board.GetConnectivity()
    graph.RecalculateRatsnest()
    print(stage, "opens", graph.GetUnconnectedCount(False))
    items = []
    for track in board.GetTracks():
        if track.Type() != p.PCB_TRACE_T:
            continue
        end = p.VECTOR2I()
        if graph.TestTrackEndpointDangling(track, True, end):
            print(track.GetNetname(), board.GetLayerName(track.GetLayer()),
                  *track.GetStart(), *track.GetEnd(), *end)
            items.append(track)
    print(stage, "dangling", len(items))
    return items


print("net layer start_x_nm start_y_nm end_x_nm end_y_nm dangling_x_nm dangling_y_nm")
for stage in ("saved", "after_first_trim"):
    for item in inspect(stage):
        board.Delete(item)
inspect("after_second_trim")
for zone in board.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
assert p.ZONE_FILLER(board).Fill(board.Zones())
inspect("after_refill")
