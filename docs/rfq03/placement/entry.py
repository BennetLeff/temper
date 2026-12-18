"""Read the eight entry circuits on a disposable board. Output in KiCad nm."""

import sys
from pathlib import Path

import pcbnew as k

b = k.LoadBoard(str(Path(sys.argv[1]).resolve()))
assert b and k.GetBuildVersion() == "10.0.4"


def xy(v):
    return (v.x, v.y)


def pad_shape(p):
    assert xy(p.GetOffset()) == (0, 0)
    width, height = xy(p.GetSize())
    angle = p.GetOrientationDegrees()
    assert angle % 90 == 0 and p.IsOnLayer(k.F_Cu)
    if angle % 180:
        width, height = height, width
    if p.GetShape() == k.PAD_SHAPE_OVAL:
        radius = min(width, height) // 2
    else:
        assert p.GetShape() == k.PAD_SHAPE_ROUNDRECT
        radius = int(p.GetRoundRectCornerRadius())
    return (*xy(p.GetPosition()), width, height, radius)


gnd = [o for o in b.GetTracks() if o.GetNetname() == "selv_gnd"]
vias = {xy(o.GetPosition()): o for o in gnd if isinstance(o, k.PCB_VIA)}
traces = [o for o in gnd if not isinstance(o, k.PCB_VIA) and o.GetLayer() == k.F_Cu]
used = set()
j = b.FindFootprintByReference("J3")
for i in range(4):
    pin = j.FindPadByNumber(str(i + 1))
    for name in (f"C{i + 42}", f"D{i + 2}"):
        f = b.FindFootprintByReference(name)
        line = f.FindPadByNumber("1")
        ground = f.FindPadByNumber("2")
        assert line.GetNetname() == pin.GetNetname() and ground.GetNetname() == "selv_gnd"
        # Test an actual F.Cu endpoint in this pad with the other end on
        # the through-via center. A nearby via on the same net is insufficient.
        ends = []
        for track in traces:
            a, c = track.GetStart(), track.GetEnd()
            for p, v in ((a, c), (c, a)):
                if xy(v) in vias and ground.HitTest(p):
                    ends.append((xy(p), xy(v), track.GetWidth()))
        ((local, via, width),) = ends
        assert (
            via not in used and vias[via].BottomLayer() == k.B_Cu and vias[via].TopLayer() == k.F_Cu
        )
        used.add(via)
        print(
            name,
            *pad_shape(pin),
            *pad_shape(line),
            *pad_shape(ground),
            *local,
            *via,
            width,
            sep="\t",
        )
assert len(used) == 8
