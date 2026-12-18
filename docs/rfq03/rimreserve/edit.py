"""Straighten In2 on a scratch U251 and restore the fourth 0.195 mm setting."""
import runpy
from pathlib import Path
import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
before = api["inventory"](b), api["fixed"](b)
tracks, fixed = before
old = [(184200000, 39600000), (184000000, 39600000), (183800000, 39800000),
       (183700000, 39800000), (183600000, 39900000)]
new = [old[0], (184100000, 39700000), (184000000, 39800000), (183900000, 39900000), old[4]]
changes = dict(zip(zip(old, old[1:]), zip(new, new[1:])))
for t in list(b.GetTracks()):
    key = api["uid"](t)
    net, locked, spec, a, z = tracks[key]
    if net != "RIM_SENSE" or (a, z) not in changes:
        continue
    assert not locked and t.GetClass() == "PCB_TRACK" and spec == (k.In2_Cu, 150000)
    result = changes.pop((a, z))
    a, z = result
    t.SetStart(k.VECTOR2I(*a))
    t.SetEnd(k.VECTOR2I(*z))
    tracks[key] = (net, locked, spec, a, z)
assert not changes
(zone,) = [z for z in b.Zones() if z.GetZoneName() == "RIM_FRONT_3"]
assert zone.GetLayer() == k.In1_Cu and zone.GetLocalClearance() == 175000
zone.SetLocalClearance(195000)
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert (api["inventory"](out), api["fixed"](out)) == before
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
