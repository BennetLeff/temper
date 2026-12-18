"""Add In4 return windows on a temporary U225 board. No drill or pad moves."""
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
changes = {
    ((181300000, 28800000), (181400000, 23425875)): ((181460000, 28200000), (181400000, 23425875)),
    ((181100000, 28800000), (181100000, 28600000)): ((181300000, 28800000), (181460000, 28200000)),
    ((181100000, 28600000), (180700000, 28200000)): ((181300000, 28800000), (180700000, 28200000)),
    ((181100000, 29800000), (181100000, 28800000)): ((181300000, 29600000), (181300000, 28800000)),
    ((181000000, 29900000), (181100000, 29800000)): ((181000000, 29900000), (181300000, 29600000)),
}
for t in b.GetTracks():
    key = api["uid"](t)
    net, locked, spec, a, z = tracks[key]
    if net != "RIM_SENSE" or (a, z) not in changes:
        continue
    assert not locked and t.GetClass() == "PCB_TRACK" and spec == (k.B_Cu, 150000)
    a, z = changes.pop((a, z))
    t.SetStart(k.VECTOR2I(*a))
    t.SetEnd(k.VECTOR2I(*z))
    tracks[key] = (net, locked, spec, a, z)
assert not changes
(base,) = [z for z in b.Zones() if z.GetZoneName() == "J3_RETURN"]
assert base.GetAssignedPriority() == 1 and base.GetNetname() == "selv_gnd"
windows = [
    (180750000, 24100000, 182050000, 25200000),
    (180000000, 27500000, 182000000, 29500000),
    (183800000, 34600000, 185000000, 35600000),
    (183500000, 38900000, 184900000, 40300000),
]
for i, (left, top, right, bottom) in enumerate(windows):
    z = base.Duplicate()
    z.SetLayer(k.In4_Cu)
    z.SetZoneName(f"RIM_RETURN_{i}")
    z.SetLocalClearance(195000)
    p = z.Outline()
    p.RemoveOutline(0)
    p.NewOutline()
    for x, y in [(left, top), (right, top), (right, bottom), (left, bottom)]:
        p.Append(x, y)
    for other in b.Zones():
        if (other.IsOnLayer(k.In4_Cu) and not other.GetIsRuleArea()
                and other.GetAssignedPriority() >= 1):
            test = k.SHAPE_POLY_SET(p)
            test.BooleanIntersection(other.Outline())
            assert test.Area() == 0, other.GetZoneName()
    b.Add(z)
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
# Preserve the four pilot UUIDs. KiCad orders zones and plotted regions by
# UUID, and the KiCad 10 Python interface only exposes a read-only property.
zone_ids = (
    "d068b0a7-30a0-4bd7-98c6-7944dfc4a518",
    "3e5645d9-f099-464e-951e-94cac011f39b",
    "a4356114-7244-4362-a494-b9f9d6aaee23",
    "617627fe-9e82-43bf-a1dc-9c9f9ab8edef",
)
data = path.read_text()
for i, target in enumerate(zone_ids):
    (zone,) = [z for z in b.Zones() if z.GetZoneName() == f"RIM_RETURN_{i}"]
    old = zone.m_Uuid.AsString()
    assert data.count(old) == 1 and target not in data
    data = data.replace(old, target)
path.write_text(data)
assert k.SaveBoard(str(path), k.LoadBoard(str(path)))
out = k.LoadBoard(str(path))
assert (api["inventory"](out), api["fixed"](out)) == before
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
