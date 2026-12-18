"""Read the saved board through KiCad and check containment independent of DRC."""

import math
import sys
from pathlib import Path

import pcbnew as k

# Independent transcription of physical centers (u,v), drill, envelope radius.
# The open H5 notch has a rule area but no footprint or round drill.
UI = {
    "H1": (-99, 38, 7, 4.5),
    "H2": (-99, 82, 7, 4.5),
    "H3": (29, 38, 7, 4.5),
    "H4": (29, 82, 7, 4.5),
    "H5": (-104, 60, 3.4, 3.5),
    "H6": (34, 60, 3.4, 3.5),
    "H7": (-75, 92, 3.4, 3.5),
    "H8": (5, 92, 3.4, 3.5),
}
TAB = {
    "H1": (83, 42, 2.7, 3),
    "H2": (83, 64, 2.7, 3),
    "H3": (138, 53, 2.7, 3),
}


def xy(p):
    return p.x / 1e6, p.y / 1e6


def points(chain):
    return [xy(chain.CPoint(i)) for i in range(chain.PointCount())]


def segments_distance(center, ring):
    def distance(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        x, y = center[0] - a[0], center[1] - a[1]
        t = min(1, max(0, (x * dx + y * dy) / (dx * dx + dy * dy)))
        return math.hypot(x - t * dx, y - t * dy)

    return min(distance(p, ring[i - 1]) for i, p in enumerate(ring))


def pad_distance(center, pad):
    box = pad.GetBoundingBox()
    x, y = center
    return math.hypot(
        max(0, box.GetLeft() / 1e6 - x, x - box.GetRight() / 1e6),
        max(0, box.GetTop() / 1e6 - y, y - box.GetBottom() / 1e6),
    )


def check_area(zone, center, radius):
    assert set(zone.GetLayerSet().Seq()) == {k.F_Cu, k.In1_Cu, k.In2_Cu, k.B_Cu}
    assert zone.GetDoNotAllowTracks() and zone.GetDoNotAllowVias() and zone.GetDoNotAllowZoneFills()
    assert zone.Outline().OutlineCount() == 1 and not zone.Outline().HasHoles()
    ring = points(zone.Outline().Outline(0))
    # Match all 192 points, including their order. A polygon's inradius is
    # slightly smaller than the vertex radius used for the circular graphic.
    assert len(ring) == 192
    for i, p in enumerate(ring):
        angle = -2 * math.pi * i / len(ring)
        target = center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)
        assert math.dist(p, target) < 0.000002, (p, target)
    return segments_distance(center, ring)


def check_hole(fp, center, drill, radius):
    assert fp.GetFPIDAsString() == f"Temper_UI_holes:NPTH_{drill:g}mm"
    assert fp.IsBoardOnly() and fp.IsExcludedFromBOM() and fp.IsExcludedFromPosFiles()
    assert not fp.AllowMissingCourtyard() and xy(fp.GetPosition()) == center
    (pad,) = fp.Pads()
    assert pad.GetAttribute() == k.PAD_ATTRIB_NPTH and not pad.GetNetname()
    assert xy(pad.GetPosition()) == center and xy(pad.GetDrillSize()) == (drill, drill)
    shapes = list(fp.GraphicalItems())
    assert len(shapes) == 2 and {s.GetLayer() for s in shapes} == {k.F_CrtYd, k.B_CrtYd}, "faces"
    for circle in shapes:
        assert circle.GetShape() == k.SHAPE_T_CIRCLE and circle.GetWidth() == 50000
        assert xy(circle.GetCenter()) == center, "off center"
        assert circle.GetRadius() == radius * 1e6, "radius"


def measure(job):
    assert k.GetBuildVersion() == "10.0.4"
    assert k.GetSettingsManager().LoadProject(str(Path(job + ".kicad_pro").resolve()), True)
    board = k.LoadBoard(str(Path(job + ".kicad_pcb").resolve()))
    spec = {"ui": UI, "tab": TAB}[job]
    holes = {
        fp.GetReference(): fp for fp in board.GetFootprints() if fp.GetReference().startswith("H")
    }
    assert set(holes) == set(spec) - {"H5"}
    zones = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName().endswith("_keepout")]
    areas = {z.GetZoneName(): z for z in zones}
    assert len(zones) == len(spec) and set(areas) == {ref + "_keepout" for ref in spec}
    outline = k.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline, False) and outline.OutlineCount() == 1
    assert outline.HoleCount(0) == int(job == "ui")
    rings = [points(outline.Outline(0))] + [
        points(outline.Hole(0, i)) for i in range(outline.HoleCount(0))
    ]
    pads = [p for p in board.GetPads() if p.GetAttribute() != k.PAD_ATTRIB_NPTH]
    for ref, (u, v, drill, radius) in spec.items():
        center = (u + 126, 116 - v)
        inside = check_area(areas[ref + "_keepout"], center, radius)
        gap, neighbour = min(
            (
                pad_distance(center, p) - radius,
                p.GetParentFootprint().GetReference() + "." + p.GetNumber(),
            )
            for p in pads
        )
        assert gap > 0
        edge = "-"
        if ref != "H5":
            fp = holes[ref]
            check_hole(fp, center, drill, radius)
            assert outline.Contains(fp.GetPosition())
            margin = min(segments_distance(center, ring) for ring in rings) - radius
            assert margin > 0
            edge = f"{margin:.6f}"
        else:
            assert not outline.Contains(k.VECTOR2I(k.FromMM(center[0]), k.FromMM(center[1])))
        magnet = "-"
        if job == "tab":
            clearance = math.dist((u, v), (110, 53)) - 25 - radius
            assert clearance >= 0
            magnet = f"{clearance:.6f}"
        print(
            job,
            ref,
            *center,
            drill,
            radius,
            f"{inside:.6f}",
            edge,
            neighbour,
            f"{gap:.6f}",
            magnet,
            "notch" if ref == "H5" else "F+B",
            sep="\t",
        )


if __name__ == "__main__":
    measure(sys.argv[1])
