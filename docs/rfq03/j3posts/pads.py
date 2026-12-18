"""Recover post centres and midpoint from the compiled review, in board coordinates."""
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
pcb = k.LoadBoard(str(Path("ready/board/controller.kicad_pcb").resolve()))
assert pcb.GetDesignSettings().GetBoardThickness() == 1600000
assert any(
    line.GetLayer() == k.Edge_Cuts and line.GetShape() == k.SHAPE_T_SEGMENT
    and tuple(line.GetStart()) == (20000000, 20000000)
    and tuple(line.GetEnd()) == (226000000, 20000000)
    for line in pcb.GetDrawings()
)
holes = {3: 4, 7: 12, 9: 4, 10: 3, 12: 3, 15: 5}
assert sum(holes.values()) == 31
assert sum(p.GetDrillSize().x == 950000 for p in pcb.GetPads()) == 31
with open("holes", "w") as out:
    for number, count in holes.items():
        name = f"J{number}"
        fp = pcb.FindFootprintByReference(name)
        assert not fp.IsFlipped() and fp.GetPadCount() == count
        assert fp.GetValue() == f"B{count}B-XH-A(LF)(SN)"
        direction = -1 if number == 9 else 1
        assert fp.GetOrientationDegrees() == (180 if number == 9 else 0)
        x, y = fp.GetPosition()
        for n in range(count):
            pad = fp.FindPadByNumber(str(n + 1))
            assert pad.GetAttribute() == k.PAD_ATTRIB_PTH
            assert pad.GetDrillShape() == k.PAD_DRILL_SHAPE_CIRCLE
            assert tuple(pad.GetDrillSize()) == (950000, 950000)
            assert tuple(pad.GetPosition()) == (x + n * direction * 2500000, y)
            print(name, n + 1, *pad.GetPosition(), direction, file=out)
for ref in ["C42", "C43", "C44", "C45", "D2", "D3", "D4", "D5", "J3"]:
    fp = pcb.FindFootprintByReference(ref)
    assert fp.IsFlipped() == (ref != "J3")
    x, y = fp.GetPosition()
    if ref == "J3":
        a, b = (fp.FindPadByNumber(n).GetPosition() for n in "14")
        assert (a.x, b.x, a.y, b.y) == (206250000, 213750000, 23570875, 23570875)
        x = (a.x + b.x) // 2
    print(ref, x, y, fp.GetOrientationDegrees())
