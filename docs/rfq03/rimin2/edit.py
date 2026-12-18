"""Deflect the In2 rim trace around three antipads on a scratch U280."""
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
old = [(184200,39600),(184100,39700),(184000,39800),(183900,39900),
       (183600,39900),(181800,39900),(181500,39900),(181400,40000),
       (181300,40000),(181200,40100),(180300,40100),(179600,40800)]
new = [old[0],(184125,39700),(183975,39900),(183900,40000),
       (183500,40000),(183200,40000),(183100,39900),(182000,39900),
       (181800,39900),(181500,40200),(180200,40200),old[-1]]
def pairs(points):
    nm = [(x*1000,y*1000) for x,y in points]
    return zip(nm,nm[1:])
changes = dict(zip(pairs(old), pairs(new)))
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
