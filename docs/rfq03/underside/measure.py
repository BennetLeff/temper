"""Project B.Cu sensor-entry copper onto the actual local In4 pour."""

import math
import sys
from pathlib import Path

import pcbnew as k

(mode,) = sys.argv[1:]

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
b = k.LoadBoard(str(Path("controller.kicad_pcb").resolve()))
zones = [z for z in b.Zones() if z.IsOnLayer(k.In4_Cu) and not z.GetIsRuleArea()]
assert len(zones) == (1 if mode in {"original", "moved"} else 2) and all(
    z.GetNetname() == "selv_gnd" and z.IsFilled() for z in zones
)
plane = k.SHAPE_POLY_SET()
for z in zones:
    plane.BooleanAdd(z.GetFilledPolysList(k.In4_Cu))
# A nearby island is not evidence of a continuous plane.
regions = [plane.Subset(i, i + 1) for i in range(plane.OutlineCount())]
plane = max(regions, key=lambda p: p.Area())
assert plane.OutlineCount() == 1 and plane.Area() > 13900e12
j = b.FindFootprintByReference("J3")
assert len([f for f in b.GetFootprints() if f.IsFlipped()]) == 8
tracks = [t for t in b.GetTracks() if not isinstance(t, k.PCB_VIA) and t.GetLayer() == k.B_Cu]
vias = [v for v in b.GetTracks() if isinstance(v, k.PCB_VIA)]
assert len(vias) == 1329 and all(v.GetDrillValue() == 300000 for v in vias)
used = set()


def polygon(obj, e=0, side=k.ERROR_OUTSIDE):
    p = k.SHAPE_POLY_SET()
    obj.TransformShapeToPolygon(p, k.B_Cu, e, 1000, side)
    assert p.OutlineCount()
    return p


rows = []
positions = ["part\tX\tY"]
pads = ["land\tX\tY\twidth\theight\tradius"]


def land(pad):
    assert pad.IsOnLayer(k.B_Mask) and pad.GetSolderMaskExpansion(k.B_Mask) == 0
    assert pad.GetOrientationDegrees() % 180 == 0
    xy = pad.GetPosition()
    size = pad.GetSize(k.B_Cu)
    shape = pad.GetShape(k.B_Cu)
    assert shape in (k.PAD_SHAPE_OVAL, k.PAD_SHAPE_ROUNDRECT)
    r = (
        min(size.x, size.y) // 2
        if shape == k.PAD_SHAPE_OVAL
        else pad.GetRoundRectCornerRadius(k.B_Cu)
    )
    name = pad.GetParentFootprint().GetReference() + "." + pad.GetNumber()
    pads.append(name + "\t" + "\t".join(f"{v / 1e6:.6f}" for v in [xy.x, xy.y, size.x, size.y, r]))


for i in range(4):
    pin = j.FindPadByNumber(str(i + 1))

    # A shared stitch is allowed. Also report the distance to the dedicated return.
    def transition(v, pin=pin):
        dv = v.GetPosition() - pin.GetPosition()
        return math.hypot(dv.x, dv.y) / 1e6

    nearest = min(
        transition(v)
        for v in vias
        if v.GetNetname() == "selv_gnd"
        and v.TopLayer() == k.F_Cu
        and v.BottomLayer() == k.B_Cu
        and transition(v) <= 3
        and plane.Contains(v.GetPosition())
    )
    land(pin)
    for name in (f"C{42 + i}", f"D{2 + i}"):
        f = b.FindFootprintByReference(name)
        sig = f.FindPadByNumber("1")
        gnd = f.FindPadByNumber("2")
        assert f.IsFlipped() and sig.GetNetname() == pin.GetNetname()
        (line,) = [
            t
            for t in tracks
            if t.GetStart() == pin.GetPosition() and t.GetEnd() == sig.GetPosition()
        ]
        (link,) = [t for t in tracks if t.GetStart() == gnd.GetPosition()]
        (via,) = [v for v in vias if v.GetPosition() == link.GetEnd()]
        assert via.GetNetname() == link.GetNetname() == gnd.GetNetname() == "selv_gnd"
        assert line.GetNetname() == sig.GetNetname()
        assert line.GetWidth() == 300000 and link.GetWidth() == 400000
        assert via.m_Uuid.AsString() not in used
        used.add(via.m_Uuid.AsString())
        assert plane.Contains(via.GetPosition())
        delta = via.GetPosition() - pin.GetPosition()
        stitch = math.hypot(delta.x, delta.y) / 1e6
        assert line.GetLength() <= 3e6 and nearest <= 3.0, (name, stitch)
        land(sig)
        land(gnd)
        xy = f.GetPosition()
        positions.append(f"{name}\t{xy.x / 1e6:.3f}\t{xy.y / 1e6:.3f}")
        areas = []
        for bump in (0, 125000, 175000):
            p = polygon(line, bump)
            p.BooleanAdd(polygon(sig, bump))
            p.BooleanSubtract(polygon(pin, 200000, k.ERROR_INSIDE))
            assert p.Area() > 0
            p.BooleanSubtract(plane)
            areas.append(p.Area() / 1e12)
        if mode == "final":
            assert areas[0] == areas[1] == 0, (name, areas)
        pos = via.GetPosition()
        rows.append(
            f"{mode}\t{name}\t{pos.x / 1e6:.3f}\t{pos.y / 1e6:.3f}\t{stitch:.6f}\t{nearest:.6f}\t{line.GetLength() / 1e6:.6f}\t"
            + "\t".join(f"{a:.9f}" for a in areas)
        )
assert len(pads) == 21 and len(used) == 8
for filename, values in (("projection", rows), ("positions", positions), ("lands", pads)):
    Path(filename + ".tsv").write_text("\n".join(values) + "\n")
