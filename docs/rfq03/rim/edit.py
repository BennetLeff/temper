"""KiCad bridge. Move exactly one unlocked joint of the U217 controller."""
import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
tracks = api["inventory"](b)
fixed = api["fixed"](b)
assert len(tracks) == 7022 and len(fixed[1]) == 1078
before = (183300000, 31700000)
after = (183400000, 31000000)
ends = {((181000000, 30000000), before), (before, (184200000, 32600000))}
for t in b.GetTracks():
    uid = api["uid"](t)
    net, locked, spec, a, z = tracks[uid]
    if before not in (a, z) or net != "RIM_SENSE":
        continue
    assert not locked and t.GetClass() == "PCB_TRACK" and spec == (k.B_Cu, 150000)
    ends.remove((a, z))
    if a == before:
        a = after
        t.SetStart(k.VECTOR2I(*a))
    else:
        z = after
        t.SetEnd(k.VECTOR2I(*z))
    tracks[uid] = (net, locked, spec, a, z)
assert not ends
for zone in b.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert api["inventory"](out) == tracks and api["fixed"](out) == fixed
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
