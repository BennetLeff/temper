"""Redistribute one redundant In2 split to the rear on scratch U298."""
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
# Match oriented endpoints in integer nm, including the off-grid J12 pad.
B, I = k.B_Cu, k.In2_Cu
j = (181400000,23425875)
via = (181300000,28800000)
old = (181460000,28350000)
north = (181400000,27400000)
south = (181650000,28200000)
a, mid, z = [(x,40000000) for x in (183900000,183500000,183200000)]
changes = {(B,old,j):(B,north,j), (B,via,old):(B,via,south),
           (I,a,mid):(I,a,z), (I,mid,z):(B,south,north)}
for t in list(b.GetTracks()):
    key = api["uid"](t)
    net, locked, spec, a, z = tracks[key]
    src = (spec[0],a,z)
    if net != "RIM_SENSE" or src not in changes:
        continue
    assert not locked and t.GetClass() == "PCB_TRACK" and spec == (spec[0],150000)
    layer, a, z = changes.pop(src)
    t.SetLayer(layer)
    t.SetStart(k.VECTOR2I(*a))
    t.SetEnd(k.VECTOR2I(*z))
    tracks[key] = (net, locked, (layer,150000), a, z)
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
