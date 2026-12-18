"""Drive KiCad's refill on a scratch copy of the coordinated J3 trial."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
inventory, fixed = api["inventory"], api["fixed"]
before, parts = inventory(b), fixed(b)
old = (182400000, 31700000)
new = (182190000, 31560000)
expected = dict(before)
changes = set()
for item in b.GetTracks():
    key = api["uid"](item)
    net, locked, spec, a, z = before[key]
    if old not in (a, z):
        continue
    assert net == "RTD_RAIL_OK" and not locked
    if isinstance(item, k.PCB_VIA):
        assert a == z and spec == (k.F_Cu, k.B_Cu, 300000, 600000)
        item.SetPosition(k.VECTOR2I(*new))
        changes.add("via")
    elif a == old:
        assert spec == (k.F_Cu, 150000) and z == (182600000, 32000000)
        item.SetStart(k.VECTOR2I(*new))
        changes.add("front")
    else:
        assert spec == (k.B_Cu, 150000) and a == (180900000, 33200000)
        item.SetEnd(k.VECTOR2I(*new))
        changes.add("back")
    expected[key] = (net, locked, spec, new if a == old else a, new if z == old else z)
assert changes == {"via", "front", "back"}
assert len(before) == 7022 and sum(expected[i] != before[i] for i in before) == 3
for zone in b.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert inventory(out) == expected and fixed(out) == parts
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
