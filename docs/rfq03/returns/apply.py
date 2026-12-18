"""Apply the U114 delta to a disposable board without changing its project."""

import csv
import runpy
import sys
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
stage = sys.argv[1]
assert stage in ("refined", "complete")
finish = stage == "complete"
assert len(prior) == (7027 if finish else 7020) and len(parts[1]) == 1078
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
with Path(__file__).with_name("path.tsv" if finish else "edits.tsv").open() as f:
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
            if net == "rtd2_refin_n":
                # Follow the one relocated analog via with its existing window.
                (z,) = [
                    z
                    for z in b.Zones()
                    if z.GetZoneName().startswith("LOCAL_RETURN") and z.Outline().Contains(start)
                ]
                assert (
                    xy(z.Outline().BBox().Centre()) == (107800000, 40900000)
                    and z.GetLocalClearance() == 195000
                )
                z.Move(end - z.Outline().BBox().Centre())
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
assert (len(deleted), len(created), len(moved)) == ((19, 14, 1) if finish else (30, 37, 5))
base = next(z for z in b.Zones() if z.GetZoneName() == "J3_RETURN")
assert (
    base.IsOnLayer(k.In4_Cu) and base.GetAssignedPriority() == 1 and base.GetNetname() == "selv_gnd"
)
run = [(99900000, 54300000), (172100000, 53900000), (181400000, 56300000), (208700000, 55400000)]
endpoints = [(215300000, 49500000), (216500000, 50700000)]
mosi = (217300000, 49500000)
windows = (
    [(k.In1_Cu, run + endpoints + [mosi]), (k.In4_Cu, endpoints)] if finish else [(k.In4_Cu, run)]
)
for layer, centres in windows:
    merged = k.SHAPE_POLY_SET()
    for x, y in centres:
        assert ("UI_MOSI" if (x, y) == mosi else "UI_SCK", x, y) in holes
        square = k.SHAPE_POLY_SET()
        square.NewOutline()
        for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            square.Append(x + dx * 700000, y + dy * 700000)
        merged.BooleanAdd(square)
    # The three end windows intersect. Preserve the union without overlapping
    # same-priority zones, including where KiCad 10.99 reports no violation.
    count, overlap = {7: (5, 160000000000), 2: (1, 40000000000), 4: (4, 0)}[len(centres)]
    assert merged.OutlineCount() == count and merged.Area() == len(centres) * 1400000**2 - overlap
    for i in range(count):
        z = base.Duplicate()
        z.SetLayer(layer)
        z.SetZoneName(f"SCLK_{layer}_{i}" if finish else f"SCK_{i}")
        z.SetLocalClearance(195000)
        z.Outline().RemoveOutline(0)
        z.Outline().BooleanAdd(merged.Subset(i, i + 1))
        b.Add(z)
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
