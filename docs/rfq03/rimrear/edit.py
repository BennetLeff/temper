"""Rear RIM_SENSE path trial on a private U266 controller."""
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
# The ordered path runs from J12 through the fixed branch via to the In2 transfer.
chain = [(181400000, 23425875), (181460000, 28200000), (181300000, 28800000),
         (181300000, 29600000), (181000000, 29900000), (181000000, 30000000),
         (183400000, 31000000), (184200000, 32600000), (184200000, 39600000)]
trial = [chain[0], (181460000, 28350000), chain[2], (181370000, 29910000),
         chain[6], (184345000, 33900000), (184065000, 35100000),
         (184270000, 39000000), chain[-1]]
changes = {frozenset(pair): dict(zip(pair, out))
           for pair, out in zip(zip(chain, chain[1:]), zip(trial, trial[1:]))}
for t in list(b.GetTracks()):
    key = api["uid"](t)
    net, locked, spec, a, z = tracks[key]
    segment = frozenset((a, z))
    if net != "RIM_SENSE" or segment not in changes:
        continue
    assert not locked and t.GetClass() == "PCB_TRACK" and spec == (k.B_Cu, 150000)
    replacement = changes.pop(segment)
    a, z = replacement[a], replacement[z]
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
