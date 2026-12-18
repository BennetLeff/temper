"""Apply one logged U135 edit to a disposable board via the existing pcbnew adapter."""

import runpy
import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
variant = sys.argv[1]
assert variant in ("balanced", "miss")
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
xy, uid = api["xy"], api["uid"]
tracks = api["inventory"](b)
parts, pads = api["fixed"](b)
assert len(tracks) == 7022 and len(pads) == 1078
# Common placement and two via moves. The miss control retains the original
# front sense and clock bends and the original force via.
moves = {
    ("RTD_SCK", 209696000, 26430000): (209696000, 26570000),
    ("rtd_sense_n_ext", 210500000, 27700000): (210500000, 27875000),
    ("rtd_sense_n_ext", 213950000, 24848000): (213800000, 24955000),
}
if variant == "balanced":
    moves.update(
        {
            ("rtd_sense_n_ext", 208920000, 26850000): (208920000, 27050000),
            ("rtd_force_n", 214600000, 25500000): (214650000, 25525000),
            ("rtd_sense_n_ext", 214850000, 24760000): (214850000, 24700000),
            ("RTD_SCK", 213900000, 26000000): (213900000, 25930000),
        }
    )
for ref, dy in [
    ("C42", 39000),
    ("C43", 39000),
    ("C44", 39000),
    ("C45", 39000),
    ("J3", 78000),
    ("D3", 122000),
    ("D5", 45000),
]:
    f = b.FindFootprintByReference(ref)
    assert not f.IsLocked()
    for pad in f.Pads():
        net, num, (x, y) = pads[uid(pad)]
        moves[net, x, y] = (x, y + dy)
        pads[uid(pad)] = (net, num, (x, y + dy))
    f.SetPosition(f.GetPosition() + k.VECTOR2I(0, dy))
    name, _, *pose = parts[uid(f)]
    parts[uid(f)] = (name, xy(f.GetPosition()), *pose)

used = set()
vias = 0
for t in b.GetTracks():
    net, locked, spec, a, z = tracks[uid(t)]
    start, end = moves.get((net, *a), a), moves.get((net, *z), z)
    if (a, z) == (start, end):
        continue
    assert not locked
    if isinstance(t, k.PCB_VIA):
        assert spec == (k.F_Cu, k.B_Cu, 300000, 600000)
        t.SetPosition(k.VECTOR2I(*start))
        vias += 1
    else:
        t.SetStart(k.VECTOR2I(*start))
        t.SetEnd(k.VECTOR2I(*end))
    used.update((net, *p) for p in (a, z) if (net, *p) in moves)
    tracks[uid(t)] = (net, locked, spec, start, end)
assert used == moves.keys() and vias == (3 if variant == "balanced" else 2)
for zone in b.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert api["inventory"](out) == tracks and api["fixed"](out) == (parts, pads)
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
