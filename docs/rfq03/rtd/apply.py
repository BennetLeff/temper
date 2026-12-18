"""Apply the U135 delta to a disposable board without changing its project."""

import csv
import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
src = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(src.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(src))
items = runpy.run_path("../adapters/items.py")
xy, uid = items["xy"], items["uid"]
parts = items["fixed"](b)
prior = items["inventory"](b)
assert len(prior) == 7022 and len(parts[1]) == 1078
assert sum(z.GetZoneName().startswith("J7_CLOCK_") for z in b.Zones()) == 5
assert not any(z.GetZoneName().startswith("RTD_CLOCK_") for z in b.Zones())
tracks = {}
holes = {}
for t in b.GetTracks():
    if t.IsLocked():
        continue
    if isinstance(t, k.PCB_VIA):
        holes[(t.GetNetname(), *xy(t.GetPosition()))] = t
    elif t.GetWidth() == 150000:
        key = (t.GetNetname(), b.GetLayerName(t.GetLayer()), *xy(t.GetStart()), *xy(t.GetEnd()))
        assert key not in tracks
        tracks[key] = t

deleted = set()
created = set()
moved = set()
with Path(__file__).with_name("edits.tsv").open() as f:
    reader = csv.reader(f, delimiter="\t")
    next(reader)
    for op, net, layer, *coords in reader:
        x, y, u, v = map(int, coords)
        start, end = k.VECTOR2I(x, y), k.VECTOR2I(u, v)
        assert start != end
        if op == "move":
            h = holes.pop((net, x, y))
            assert layer == "via" and h.GetDrillValue() == 300000 and h.GetWidth(k.In1_Cu) == 600000
            moved.add(uid(h))
            h.SetPosition(end)
        elif op == "-":
            t = tracks.pop((net, layer, x, y, u, v))
            deleted.add(uid(t))
            b.Delete(t)
        else:
            assert op == "+" and layer in ("F.Cu", "B.Cu", "In2.Cu", "In3.Cu")
            t = k.PCB_TRACK(b)
            t.SetNet(b.FindNet(net))
            t.SetLayer(b.GetLayerID(layer))
            t.SetWidth(150000)
            t.SetStart(start)
            t.SetEnd(end)
            b.Add(t)
            created.add(uid(t))
assert (len(deleted), len(created), len(moved)) == (58, 58, 3)
# Center the local windows only on the transitions used on that side.
(base,) = [z for z in b.Zones() if z.GetZoneName() == "J3_RETURN"]
assert base.GetAssignedPriority() == 1 and base.GetNetname() == "selv_gnd"
clock = sorted((x, y) for n, x, y in holes if n == "RTD_SCK")
assert len(clock) == 15
one = [p for p in clock if p not in [(85700000, 79600000), (170800000, 38200000)]]
four = [p for p in clock if p not in [(206100000, 26600000), (209696000, 26430000)]]
assert len(one) == len(four) == 13
windows = [
    (k.In1_Cu, 175000, 630000, [(207160000, 59160000)]),
    (k.In1_Cu, 195000, 700000, one),
    (k.In4_Cu, 170000, 700000, [(162400000, 36500000), (163100000, 37700000)]),
    (k.In4_Cu, 195000, 700000, four + [(197130000, 33120000), (197800000, 34400000)]),
]
for layer, clearance, half, points in windows:
    merged = k.SHAPE_POLY_SET()
    for x, y in points:
        square = k.SHAPE_POLY_SET()
        square.NewOutline()
        for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            square.Append(x + dx * half, y + dy * half)
        merged.BooleanAdd(square)
    if layer == k.In1_Cu and clearance == 195000:
        # Extend the three intersecting J3 windows without changing their
        # priority or spacing. J3_VIA_14 keeps its original higher priority.
        original = [
            z for z in b.Zones() if z.GetZoneName() in ("J3_VIA_10", "J3_VIA_12", "J3_VIA_13")
        ]
        assert len(original) == 3
        for z in sorted(original, key=lambda z: z.GetZoneName()):
            assert z.GetAssignedPriority() == 1 and z.GetLocalClearance() == clearance
            assert z.IsOnLayer(layer) and z.GetNetname() == base.GetNetname()
            merged.BooleanAdd(z.Outline())
            b.Remove(z)
    for i in range(merged.OutlineCount()):
        z = base.Duplicate()
        z.SetLayer(layer)
        z.SetLocalClearance(clearance)
        z.SetZoneName(f"RTD_CLOCK_{layer}_{clearance}_{i}")
        z.Outline().RemoveOutline(0)
        z.Outline().BooleanAdd(merged.Subset(i, i + 1))
        b.Add(z)
assert sum(z.GetZoneName().startswith("RTD_CLOCK_") for z in b.Zones()) == 29
for layer in (k.In1_Cu, k.In4_Cu):
    zones = [
        z
        for z in b.Zones()
        if z.IsOnLayer(layer) and not z.GetIsRuleArea() and z.GetAssignedPriority() == 1
    ]
    for i, z in enumerate(zones):
        for other in zones[:i]:
            test = k.SHAPE_POLY_SET(z.Outline())
            test.BooleanIntersection(other.Outline())
            assert test.Area() == 0, (z.GetZoneName(), other.GetZoneName())
expected = items["inventory"](b)
assert prior.keys() - expected.keys() == deleted and expected.keys() - prior.keys() == created
assert {i for i in prior.keys() & expected.keys() if prior[i] != expected[i]} == moved
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(src), b)
out = k.LoadBoard(str(src))
assert items["inventory"](out) == expected and items["fixed"](out) == parts
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
