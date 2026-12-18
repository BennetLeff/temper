"""Extract copper lands and through vias in integer nanometres, including J11 contacts."""

import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
assert len(sys.argv) == 4
for i, label in enumerate(("R8", "U92", "trial")):
    path = sys.argv[i + 1]
    shapes = []
    native = []
    b = k.LoadBoard(str(Path(path).resolve()))
    rows = []
    fixed = []
    for v in b.GetTracks():
        if not isinstance(v, k.PCB_VIA):
            continue
        assert v.GetDrillValue() == 300000 and v.TopLayer() == k.F_Cu and v.BottomLayer() == k.B_Cu
        p = v.GetPosition()
        shapes.append((p, v.GetEffectiveHoleShape()))
        rows.append(("hole", v.GetNetname(), p.x, p.y))
    assert len(rows) == (1326 if label == "R8" else 1329)
    for p in b.GetPads():
        if p.GetAttribute() in (k.PAD_ATTRIB_PTH, k.PAD_ATTRIB_NPTH):
            assert p.GetDrillSize().x == p.GetDrillSize().y
            fixed.append(
                (
                    p.GetAttribute() == k.PAD_ATTRIB_PTH,
                    p.GetDrillSize().x,
                    p.GetPosition().x,
                    p.GetPosition().y,
                )
            )
            continue
        layers = [ly for ly in (k.F_Cu, k.B_Cu) if p.IsOnLayer(ly)]
        ref = p.GetParentFootprint().GetReference()
        if not layers:
            assert ref == "U4" and not p.GetNumber()
            continue
        (ly,) = layers
        side = "B" if ly == k.B_Cu else "F"
        assert p.GetOffset(ly) == k.VECTOR2I(0, 0)
        assert p.GetOrientationDegrees() % 90 == 0
        shape = p.GetShape(ly)
        assert shape in (k.PAD_SHAPE_RECT, k.PAD_SHAPE_ROUNDRECT, k.PAD_SHAPE_CIRCLE)
        wh = p.GetSize(ly)
        w, h = wh.x, wh.y
        if p.GetOrientationDegrees() % 180:
            w, h = h, w
        radius = 0
        if shape == k.PAD_SHAPE_ROUNDRECT:
            radius = p.GetRoundRectCornerRadius(ly)
        if shape == k.PAD_SHAPE_CIRCLE:
            assert w == h
            radius = w // 2
        pos = p.GetPosition()
        kind = "contact" if p.GetAttribute() == k.PAD_ATTRIB_CONN else "smd"
        if kind == "smd":
            copper = p.GetEffectiveShape(ly)
            box = p.GetBoundingBox()
            box.Inflate(500000)
            for point, hole in shapes:
                # KiCad uses a strict overlap predicate. Include exact tangencies at nm resolution.
                if box.Contains(point) and copper.Collide(hole, 1):
                    native.append(
                        (
                            point.x,
                            point.y,
                            side,
                            ref + "." + p.GetNumber(),
                            int(copper.Collide(point, 1)),
                        )
                    )
        rows.append(
            (kind, p.GetNetname(), pos.x, pos.y, w, h, radius, side, ref + "." + p.GetNumber())
        )
    assert sum(r[0] == "smd" for r in rows) == 999 and sum(r[0] == "contact" for r in rows) == 10
    Path(label + ".nm").write_text("".join("\t".join(map(str, r)) + "\n" for r in sorted(rows)))
    Path(label + ".native").write_text(
        "".join("\t".join(map(str, r)) + "\n" for r in sorted(native))
    )

assert Counter(t[0] for t in fixed) == {True: 55, False: 5}


def nm(value):
    n = Decimal(value) * 1000000
    assert n == int(n)
    return int(n)


# Parse the pinned 10.0.4 mixed-plating, absolute metric decimal output.
tools = {}
drills = []
header, body = Path("controller.drl").read_text().split("%\n")
assert "; FORMAT={-:-/ absolute / metric / decimal}" in header and "MixedPlating,1,6" in header
for line in header.splitlines():
    if line.startswith("; #@! TA.AperFunction,"):
        attr = line.split(",")[1:]
    elif line.startswith("T"):
        name, diameter = line.split("C")
        assert name not in tools
        tools[name] = (*attr, nm(diameter))
        attr = []
for line in body.splitlines():
    if line in {"G90", "G05", "M30"}:
        continue
    if line.startswith("T"):
        tool = tools[line]
        continue
    assert line.startswith("X")
    x, y = line[1:].split("Y")
    drills.append((*tool, nm(x), -nm(y)))
assert len(drills) == 1389 and len({d[-2:] for d in drills}) == len(drills)
points = []
for plating, kind, role, diameter, x, y in drills:
    if role == "ViaDrill":
        assert (plating, kind, diameter) == ("Plated", "PTH", 300000)
        points.append((x, y))
        continue
    assert role == "ComponentDrill" and (plating, kind) in {
        ("Plated", "PTH"),
        ("NonPlated", "NPTH"),
    }
    (match,) = [
        f
        for f in fixed
        if f[0] == (kind == "PTH")
        and abs(f[1] - diameter) <= 500
        and abs(f[2] - x) <= 500
        and abs(f[3] - y) <= 500
    ]
    fixed.remove(match)
assert not fixed and len(points) == 1329
Path("export.nm").write_text("".join(f"{x}\t{y}\n" for x, y in points))
