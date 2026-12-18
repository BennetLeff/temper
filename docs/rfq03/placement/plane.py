"""Project B.Cu sensor-entry copper onto the actual local In4 pour."""

from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
b = k.LoadBoard(str(Path("controller.kicad_pcb").resolve()))
(zone,) = [z for z in b.Zones() if z.IsOnLayer(k.In4_Cu) and not z.GetIsRuleArea()]
assert zone.GetNetname() == "selv_gnd" and zone.IsFilled()
plane = zone.GetFilledPolysList(k.In4_Cu)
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


rows = [
    "part\tGND_via_x\tGND_via_y\ttrace_mm\tuncovered_mm2_pad_only\tuncovered_mm2_pad_plus_0.20\tuncovered_mm2_pad_plus_0.30"
]
for i in range(4):
    pin = j.FindPadByNumber(str(i + 1))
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
        areas = []
        for margin in (0, 200000, 300000):
            p = polygon(line)
            p.BooleanAdd(polygon(sig))
            p.BooleanSubtract(polygon(pin, margin, k.ERROR_INSIDE))
            assert p.Area() > 0
            p.BooleanSubtract(plane)
            areas.append(p.Area() / 1e12)
        end = link.GetEnd()
        rows.append(
            name
            + "\t"
            + "\t".join(
                f"{v:.6f}" for v in [end.x / 1e6, end.y / 1e6, line.GetLength() / 1e6, *areas]
            )
        )
Path("plane.tsv").write_text("\n".join(rows) + "\n")
