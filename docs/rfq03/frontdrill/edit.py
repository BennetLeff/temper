"""Apply only the Rust-selected via and endpoint coordinates on a scratch board."""
import runpy
from pathlib import Path
import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
board = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
tracks, fixed = api["inventory"](board), api["fixed"](board)
moves = {}
for row in Path("../moves.tsv").read_text().splitlines():
    ref, net, x, y, u, v, *_ = row.split("\t")
    key = net, (int(x), int(y))
    assert key not in moves
    moves[key] = (int(u), int(v))
counts = {key: [] for key in moves}
for t in board.GetTracks():
    key = api["uid"](t)
    net, locked, spec, a, b = tracks[key]
    u, v = moves.get((net, a), a), moves.get((net, b), b)
    if (a, b) == (u, v):
        continue
    assert not locked
    changed = a if a != u else b
    if isinstance(t, k.PCB_VIA):
        assert a == b and spec == (k.F_Cu, k.B_Cu, 300000, 600000)
        t.SetPosition(k.VECTOR2I(*u))
        counts[net, changed].append("via")
    else:
        assert t.GetClass() == "PCB_TRACK" and ((a == u) != (b == v))
        t.SetStart(k.VECTOR2I(*u))
        t.SetEnd(k.VECTOR2I(*v))
        counts[net, changed].append("track")
    tracks[key] = net, locked, spec, u, v
assert all(sorted(c) == ["track", "track", "via"] for c in counts.values())
for z in board.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(board).Fill(board.Zones()) and k.SaveBoard(str(path), board)
out = k.LoadBoard(str(path))
assert api["inventory"](out) == tracks and api["fixed"](out) == fixed
assert out.BuildConnectivity()
g = out.GetConnectivity()
g.RecalculateRatsnest()
assert g.GetUnconnectedCount(False) == 0
