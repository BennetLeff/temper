"""Apply the tabulated three detours and remove the redundant In2 branch."""

import csv
from pathlib import Path

import pcbnew as k


def extend(board):
    rows = {}
    for o in board.GetTracks():
        if isinstance(o, k.PCB_VIA) or o.IsLocked() or o.GetWidth() != 150000:
            continue
        a, b = o.GetStart(), o.GetEnd()
        rows[(o.GetNetname(), board.GetLayerName(o.GetLayer()), a.x, a.y, b.x, b.y)] = o
    removed = changed = 0
    with Path(__file__).with_name("trim.tsv").open() as f:
        table = csv.reader(f, delimiter="\t")
        next(table)
        for name, layer, *numbers in table:
            o = rows.pop((name, layer, *map(int, numbers[:4])))
            if numbers[4:] == ["-"] * 4:
                assert (name, layer) == ("p1", "In2.Cu")
                # Every removal must leave all pad and via connections intact.
                board.Delete(o)
                removed += 1
            else:
                a, b, c, d = map(int, numbers[4:])
                o.SetStart(k.VECTOR2I(a, b))
                o.SetEnd(k.VECTOR2I(c, d))
                changed += 1
    assert (removed, changed) == (25, 10)
    header = next(z for z in board.Zones() if z.GetZoneName() == "J3_VIA_14")
    assert header.GetLocalClearance() == 190000 and header.IsOnLayer(k.In1_Cu)
    zone = header.Duplicate()
    zone.SetZoneName("J9_LOCAL")
    zone.Move(k.VECTOR2I(101500000, 24574125) - zone.Outline().BBox().Centre())
    board.Add(zone)
    analog = Path(__file__).with_name("nets.tsv").read_text().splitlines()
    windows = [
        z
        for z in board.Zones()
        if z.IsOnLayer(k.In1_Cu) and z.GetAssignedPriority() == 1 and not z.GetIsRuleArea()
    ]
    base = next(z for z in windows if z.GetZoneName() == "ANALOG_0")
    assert base.GetLocalClearance() == 195000
    centers = sorted(
        (v.GetPosition().x, v.GetPosition().y)
        for v in board.GetTracks()
        if isinstance(v, k.PCB_VIA) and v.GetNetname() in analog
    )
    count = 0
    for x, y in centers:
        if any(z.Outline().Contains(k.VECTOR2I(x, y)) for z in windows):
            continue
        z = base.Duplicate()
        z.SetZoneName("LOCAL_RETURN_" + str(count))
        z.Outline().RemoveOutline(0)
        z.Outline().NewOutline()
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            z.Outline().Append(x + dx * 700000, y + dy * 700000)
        board.Add(z)
        count += 1
    assert (len(centers), count) == (63, 45)
