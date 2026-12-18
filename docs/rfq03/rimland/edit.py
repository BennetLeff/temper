"""Apply two footprint translations and one unlocked via shift in a scratch copy."""
from pathlib import Path
import runpy

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
uid = api["uid"]
tracks = api["inventory"](b)
parts, pads = api["fixed"](b)
for ref, x, y, dx, dy in (
    ("R96", 180789102, 29058346, 45000, 0),
    ("R97", 177534026, 40178678, 100000, -50000),
):
    part = b.FindFootprintByReference(ref)
    name, old, flipped, angle, locked = parts[uid(part)]
    assert old == (x, y) and not flipped and not locked
    pos = (x + dx, y + dy)
    for pad in part.Pads():
        net, num, (u, v) = pads[uid(pad)]
        assert num in {"1", "2"} and not pad.IsLocked()
        pads[uid(pad)] = (net, num, (u + dx, v + dy))
    part.SetPosition(k.VECTOR2I(*pos))
    parts[uid(part)] = (name, pos, flipped, angle, locked)
old = (182600000, 29300000)
new = (182720000, 29420000)
changed = []
for t in b.GetTracks():
    net, locked, spec, a, z = tracks[uid(t)]
    if old not in (a, z):
        continue
    assert not locked and net == "FAN_TACH"
    start, end = (new if a == old else a), (new if z == old else z)
    if isinstance(t, k.PCB_VIA):
        assert spec == (k.F_Cu, k.B_Cu, 300000, 600000)
        t.SetPosition(k.VECTOR2I(*new))
        changed.append("via")
    else:
        assert t.GetClass() == "PCB_TRACK"
        t.SetStart(k.VECTOR2I(*start))
        t.SetEnd(k.VECTOR2I(*end))
        changed.append(b.GetLayerName(t.GetLayer()))
    tracks[uid(t)] = (net, locked, spec, start, end)
assert sorted(changed) == ["F.Cu", "In2.Cu", "via"]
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
