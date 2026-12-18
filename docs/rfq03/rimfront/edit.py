"""Add In1 return windows on a temporary U240 board. No drill or pad moves."""
import runpy
from pathlib import Path
import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
before = api["inventory"](b), api["fixed"](b)

(base,) = [z for z in b.Zones() if z.GetZoneName() == "J3_RETURN"]
assert base.GetAssignedPriority() == 1 and base.GetNetname() == "selv_gnd"
windows = [
    (178600000, 39600000, 180600000, 41600000),
    (180300000, 27800000, 182100000, 29800000),
    (179700000, 22400000, 181200000, 23900000),
    (183150000, 39000000, 184850000, 40500000),
]
for i, (left, top, right, bottom) in enumerate(windows):
    z = base.Duplicate()
    z.SetLayer(k.In1_Cu)
    z.SetZoneName(f"RIM_FRONT_{i}")
    z.SetLocalClearance(175000 if i == 3 else 195000)
    p = z.Outline()
    p.RemoveOutline(0)
    p.NewOutline()
    for x, y in [(left, top), (right, top), (right, bottom), (left, bottom)]:
        p.Append(x, y)
    for other in b.Zones():
        if (other.IsOnLayer(k.In1_Cu) and not other.GetIsRuleArea()
                and other.GetAssignedPriority() >= 1):
            test = k.SHAPE_POLY_SET(p)
            test.BooleanIntersection(other.Outline())
            assert test.Area() == 0, other.GetZoneName()
    b.Add(z)
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
# Use four fixed UUIDs. KiCad orders zones and plotted regions by
# UUID, and the KiCad 10 Python interface only exposes a read-only property.
zone_ids = (
    "33f53a3f-89b8-4e88-9fdf-0fee614b5eff",
    "f168ff7a-e7c8-4a20-9323-87c6a9e193bc",
    "ea66f48b-addf-4aaa-999f-0d35265812cf",
    "5fe9434d-3c06-4f2e-ae2e-249a1239b69d",
)
data = path.read_text()
for i, target in enumerate(zone_ids):
    (zone,) = [z for z in b.Zones() if z.GetZoneName() == f"RIM_FRONT_{i}"]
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
