"""Edit unlocked KiCad objects on a fresh U109 copy. Keep both drill variants."""

import csv
import runpy
import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
(mode,) = sys.argv[1:]
assert mode in ("fixed", "revised")
items = runpy.run_path("../adapters/items.py")
xy, uid = items["xy"], items["uid"]
src = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(src.with_suffix(".kicad_pro")), True)
board = k.LoadBoard(str(src))
parts = items["fixed"](board)
before = items["inventory"](board)
assert len(before) == 7064 and len(parts[1]) == 1078


def key(name, layer, a, b):
    assert a != b
    return name, layer, min(a, b), max(a, b)


def points(data):
    return [tuple(map(int, pair.split(","))) for pair in data.split()]


available = {}
for t in board.GetTracks():
    if isinstance(t, k.PCB_VIA) or t.IsLocked() or t.GetWidth() != 150000:
        continue
    index = key(t.GetNetname(), board.GetLayerName(t.GetLayer()), xy(t.GetStart()), xy(t.GetEnd()))
    assert index not in available
    available[index] = t

removed = set()
added = set()
with Path(__file__).with_name("paths.tsv").open() as file:
    table = csv.reader(file, delimiter="\t")
    assert next(table) == ["net", "layer", "old_nm", "new_nm"]
    for name, layer, original, change in table:
        assert layer in ("F.Cu", "In2.Cu") or (layer, name) == ("In3.Cu", "UI_SCK")
        old, new = points(original), points(change) if change != "-" else []
        if not new:
            # Remove the duplicate p1 run which ends in the other trace.
            assert (name, layer, old) == (
                "p1",
                "F.Cu",
                [(213100000, 40200000), (222800000, 40300000)],
            )
        elif old[0] != new[0]:
            # Attach the spur at the existing vertex instead of mid-segment.
            assert (name, layer, old[0], new[0]) == (
                "p1",
                "F.Cu",
                (223800000, 40300000),
                (224000000, 40300000),
            )
            assert old[-1] == new[-1]
        else:
            assert old[-1] == new[-1]
        for i, a in enumerate(old[:-1]):
            b = old[i + 1]
            tr = available.pop(key(name, layer, a, b))
            removed.add(uid(tr))
            board.Delete(tr)
        for i, a in enumerate(new[:-1]):
            b = new[i + 1]
            assert key(name, layer, a, b) not in available
            tr = k.PCB_TRACK(board)
            tr.SetNet(board.FindNet(name))
            tr.SetLayer(board.GetLayerID(layer))
            tr.SetWidth(150000)
            tr.SetStart(k.VECTOR2I(*a))
            tr.SetEnd(k.VECTOR2I(*b))
            board.Add(tr)
            added.add(uid(tr))
assert (len(removed), len(added)) == (182, 138)


def relocate(net, x, y, dy):
    start, target = k.VECTOR2I(x, y), k.VECTOR2I(x, y + dy)
    changed = []
    for obj in board.GetTracks():
        if obj.GetNetname() != net or start not in (obj.GetStart(), obj.GetEnd()):
            continue
        assert not obj.IsLocked()
        if isinstance(obj, k.PCB_VIA):
            assert obj.GetDrillValue() == 300000 and obj.GetWidth(k.In1_Cu) == 600000
            changed.append("via")
            obj.SetPosition(target)
        else:
            changed.append(board.GetLayerName(obj.GetLayer()))
            (obj.SetStart if obj.GetStart() == start else obj.SetEnd)(target)
    assert sorted(changed) == ["F.Cu", "In2.Cu", "via"]


if mode == "revised":
    relocate("rtd2_force_n", 103000000, 38100000, 35000)
    relocate("rtd2_refin_n", 107800000, 40900000, 15000)

expected = items["inventory"](board)
assert before.keys() - expected.keys() == removed and expected.keys() - before.keys() == added
assert sum(before[n] != expected[n] for n in before.keys() & expected.keys()) == (
    4 if mode == "revised" else 0
)
for z in board.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(board).Fill(board.Zones()) and k.SaveBoard(str(src), board)
out = k.LoadBoard(str(src))
assert items["fixed"](out) == parts and items["inventory"](out) == expected
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
