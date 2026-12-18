"""Apply the table to a disposable U100 board, then verify the saved result."""

import csv
import sys
from decimal import Decimal
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
(mode,) = sys.argv[1:]
assert mode in {"minimal", "routes"}
src = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(src.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(src))
assert [
    z.GetLocalClearance() for z in b.Zones() if z.IsOnLayer(k.In1_Cu) and not z.GetIsRuleArea()
] == [200000]
j3 = {p.GetNetname() for p in b.FindFootprintByReference("J3").Pads()}


def xy(o):
    return o.x, o.y


def key(o):
    return o.m_Uuid.AsString()


def segments(board):
    return {
        key(o): (
            o.GetNetname(),
            board.GetLayerName(o.GetLayer()),
            o.GetWidth(),
            o.IsLocked(),
            *xy(o.GetStart()),
            *xy(o.GetEnd()),
        )
        for o in board.GetTracks()
        if not isinstance(o, k.PCB_VIA)
    }


def fixed(board):
    vias = {
        key(o): (
            o.GetNetname(),
            xy(o.GetPosition()),
            o.GetDrillValue(),
            o.GetWidth(o.TopLayer()),
            o.TopLayer(),
            o.BottomLayer(),
            o.IsLocked(),
        )
        for o in board.GetTracks()
        if isinstance(o, k.PCB_VIA)
    }
    pads = {key(o): (o.GetNetname(), o.GetNumber(), xy(o.GetPosition())) for o in board.GetPads()}
    parts = {
        key(o): (
            o.GetReference(),
            xy(o.GetPosition()),
            o.IsFlipped(),
            o.GetOrientationDegrees(),
            o.IsLocked(),
        )
        for o in board.GetFootprints()
    }
    return vias, pads, parts


def coords(row):
    if row == ["-"] * 4:
        return None
    nums = [Decimal(v) * 1000000 for v in row]
    assert all(int(n) == n for n in nums)
    return tuple(map(int, nums))


frozen = fixed(b)
expected = segments(b)
assert len(frozen[0]) == 1328 and len(expected) == 5754 and len(frozen[1]) == 1078
mutable = {key(o): o for o in b.GetTracks() if not isinstance(o, k.PCB_VIA) and not o.IsLocked()}
source = {v: u for u, v in expected.items() if u in mutable}
counts = [0, 0, 0]
with Path(__file__).with_name(mode + ".tsv").open() as f:
    reader = csv.reader(f, delimiter="\t")
    next(reader)
    for net, layer, *sites in reader:
        assert net in j3 and layer in ("F.Cu", "In2.Cu") and len(sites) == 8
        a, d = coords(sites[:4]), coords(sites[4:])
        assert a != d
        head = (net, layer, 150000, False)
        if a is not None:
            uid = source.pop(head + a)
            line = mutable.pop(uid)
            del expected[uid]
            if d is None:
                counts[2] += 1
                b.Delete(line)
                continue
            counts[0] += 1
        else:
            counts[1] += 1
            line = k.PCB_TRACK(b)
            line.SetLayer(b.GetLayerID(layer))
            line.SetWidth(150000)
            line.SetNet(b.FindNet(net))
            b.Add(line)
        assert d[:2] != d[2:]
        line.SetStart(k.VECTOR2I(*d[:2]))
        line.SetEnd(k.VECTOR2I(*d[2:]))
        expected[key(line)] = head + d
assert counts == ([4, 7, 0] if mode == "minimal" else [61, 12, 5])

# Only adjust ground around the 15 signal vias and J3 on the first inner layer.
centers = sorted(p for net, p, *_ in frozen[0].values() if net in j3)
assert len(centers) == 15
subsets = k.SHAPE_POLY_SET()
for i, (x, y) in enumerate(centers + [(210000000, 23425875)]):
    header = i == len(centers)
    rect = k.SHAPE_POLY_SET()
    rect.NewOutline()
    rx, ry = (5160000, 1450000) if header else (825000, 825000)
    for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        rect.Append(x + dx * rx, y + dy * ry)
    if not header:
        subsets.BooleanAdd(rect)
# Two neighboring force-negative windows overlap by 0.55 mm on each axis.
# Merge them before creating same-priority zones for KiCad 10.0.4.
assert subsets.OutlineCount() == 14
assert subsets.Area() == 15 * 1650000**2 - 550000**2
windows = [subsets.Subset(i, i + 1) for i in range(subsets.OutlineCount())]
for i, polygon in enumerate(windows + [rect]):
    header = i == len(windows)
    z = k.ZONE(b)
    z.SetLayer(k.In1_Cu)
    z.SetNet(b.FindNet("selv_gnd"))
    z.SetAssignedPriority(2 if header else 1)
    z.SetZoneName("J3_VIA_" + str(i))
    z.SetPadConnection(k.ZONE_CONNECTION_THT_THERMAL)
    z.SetMinThickness(280000)
    z.SetThermalReliefGap(300000)
    z.SetThermalReliefSpokeWidth(400000)
    z.SetLocalClearance(190000 if header else 195000)
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    z.Outline().BooleanAdd(polygon)
    b.Add(z)
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
filler = k.ZONE_FILLER(b)
assert filler.Fill(b.Zones()) and k.SaveBoard(str(src), b)
out = k.LoadBoard(str(src))
assert fixed(out) == frozen and segments(out) == expected
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
