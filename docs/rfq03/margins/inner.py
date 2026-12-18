"""Local In1 projection across the old and new RTD clock transitions."""

import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
rows = ["variant\tterminal_mm\tlayer\tnet\tsegments\tbare_gap_mm2\tplus125um_gap_mm2"]
window = k.SHAPE_POLY_SET()
window.NewOutline()
for x, y in ((205.4, 25.3), (212.75, 25.3), (212.75, 27.25), (205.4, 27.25)):
    window.Append(round(x * 1e6), round(y * 1e6))
for folder in sys.argv[1:]:
    b = k.LoadBoard(str(Path(folder, "controller.kicad_pcb").resolve()))
    (z,) = [z for z in b.Zones() if z.IsOnLayer(k.In1_Cu) and not z.GetIsRuleArea()]
    assert z.GetNetname() == "selv_gnd" and z.GetLocalClearance() == 200000 and z.IsFilled()
    fill = z.GetFilledPolysList(k.In1_Cu)
    parts = [fill.Subset(i, i + 1) for i in range(fill.OutlineCount())]
    plane = max(parts, key=lambda p: p.Area())
    assert plane.Area() > 13000e12
    tracks = list(b.GetTracks())
    groups = {}
    for o in tracks:
        net = o.GetNetname()
        layer = o.GetLayer()
        if (
            isinstance(o, k.PCB_VIA)
            or layer not in (k.F_Cu, k.In2_Cu)
            or not net.startswith("rtd_")
        ):
            continue
        if not o.GetBoundingBox().Inflate(125000).Intersects(window.BBox()):
            continue
        for e in (125000, 0):
            p = k.SHAPE_POLY_SET()
            o.TransformShapeToPolygon(p, layer, e, 1000, k.ERROR_OUTSIDE)
            p.BooleanIntersection(window)
            if not p.OutlineCount():
                continue
            group = groups.setdefault(
                (b.GetLayerName(layer), net), [0, k.SHAPE_POLY_SET(), k.SHAPE_POLY_SET()]
            )
            if e:
                group[0] += 1
            group[2 if e else 1].BooleanAdd(p)
    for (layer, net), (count, *tests) in sorted(groups.items()):
        # Only remove this net's own terminal vias. No other antipad is excused.
        for extension in (200000, 205000):
            trial = [k.SHAPE_POLY_SET(poly) for poly in tests]
            for v in tracks:
                if not isinstance(v, k.PCB_VIA) or v.GetNetname() != net:
                    continue
                pad = k.SHAPE_POLY_SET()
                v.TransformShapeToPolygon(pad, k.In1_Cu, extension, 10, k.ERROR_INSIDE)
                if pad.BBox().Intersects(window.BBox()):
                    assert any(
                        s.GetNetname() == "selv_gnd"
                        and isinstance(s, k.PCB_VIA)
                        and (s.GetPosition() - v.GetPosition()).EuclideanNorm() <= 3e6
                        and plane.Contains(s.GetPosition())
                        for s in tracks
                    )
                    for test in trial:
                        test.BooleanSubtract(pad)
            for test in trial:
                test.BooleanSubtract(plane)
            gaps = [p.Area() / 1e12 for p in trial]
            rows.append(
                f"{folder}\t{extension / 1e6:.3f}\t{layer}\t{net}\t{count}\t{gaps[0]:.9f}\t{gaps[1]:.9f}"
            )
            if folder == "final" and extension == 205000:
                assert gaps == [0, 0]
print("\n".join(rows))
