"""Add five local ground zones on a disposable copy of the U34 trial."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
before = api["inventory"](b), api["fixed"](b)
vias = sorted(
    api["xy"](v.GetPosition())
    for v in b.GetTracks()
    if isinstance(v, k.PCB_VIA) and v.GetNetname() == "J7_SCK"
)
assert vias == [(94300000, 55400000), (96600000, 55400000), (97500000, 55300000)]
old, new = vias[-1], (97950000, 55550000)
expected, fixed = before
changed = set()
for o in b.GetTracks():
    key = api["uid"](o)
    net, locked, spec, a, z = expected[key]
    if old not in (a, z):
        continue
    assert net == "J7_SCK" and not locked
    if isinstance(o, k.PCB_VIA):
        assert a == z and spec == (k.F_Cu, k.B_Cu, 300000, 600000)
        o.SetPosition(k.VECTOR2I(*new))
    elif a == old:
        assert z == (97750000, 49425875) and spec == (k.B_Cu, 150000)
        o.SetStart(k.VECTOR2I(*new))
    else:
        assert a == (96862500, 55550000) and spec == (k.F_Cu, 150000)
        o.SetEnd(k.VECTOR2I(*new))
    expected[key] = (net, locked, spec, new if a == old else a, new if z == old else z)
    changed.add(key)
assert len(changed) == 3
vias[-1] = new
(pin,) = [p for p in b.FindFootprintByReference("J7").Pads() if p.GetNetname() == "J7_SCK"]
assert api["xy"](pin.GetPosition()) == (97750000, 49425875)
(base,) = [z for z in b.Zones() if z.GetZoneName() == "J3_RETURN"]
assert base.GetAssignedPriority() == 1 and base.GetNetname() == "selv_gnd"
for layer in (k.In1_Cu, k.In4_Cu):
    merged = k.SHAPE_POLY_SET()
    points = vias + ([(97700000, 50625000)] if layer == k.In4_Cu else [])
    for x, y in points:
        square = k.SHAPE_POLY_SET()
        square.NewOutline()
        for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            square.Append(x + dx * 700000, y + dy * 700000)
        merged.BooleanAdd(square)
    assert merged.OutlineCount() == len(points) - 1
    assert merged.Area() == len(points) * 1400000**2 - 50000 * 1250000
    for i in range(merged.OutlineCount()):
        z = base.Duplicate()
        z.SetLayer(layer)
        z.SetZoneName(f"J7_CLOCK_{layer}_{i}")
        z.SetLocalClearance(
            180000 if merged.Subset(i, i + 1).BBox().Centre().y < 52000000 else 195000
        )
        z.Outline().RemoveOutline(0)
        z.Outline().BooleanAdd(merged.Subset(i, i + 1))
        for other in b.Zones():
            if (
                other.IsOnLayer(layer)
                and not other.GetIsRuleArea()
                and other.GetAssignedPriority() >= 1
            ):
                test = k.SHAPE_POLY_SET(z.Outline())
                test.BooleanIntersection(other.Outline())
                assert test.Area() == 0, other.GetZoneName()
        b.Add(z)
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert (api["inventory"](out), api["fixed"](out)) == (expected, fixed)
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
