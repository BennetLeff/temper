"""Scratch-only placement and RTD clock experiment from the saved U96 board."""

import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
(mode,) = sys.argv[1:]
assert mode in ("candidate", "conflict", "back_only")
bad = mode == "conflict"
src = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(src.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(src))


def pt(x, y):
    return k.VECTOR2I(round(x * 1e6), round(y * 1e6))


def key(o):
    return o.m_Uuid.AsString()


def xy(o):
    return (o.x, o.y)


def record(o):
    if isinstance(o, k.PCB_VIA):
        geometry = (o.TopLayer(), o.BottomLayer(), o.GetDrillValue(), o.GetWidth(o.TopLayer()))
    else:
        geometry = (o.GetLayer(), o.GetWidth())
    return o.GetNetname(), o.IsLocked(), geometry, xy(o.GetStart()), xy(o.GetEnd())


def pins(board):
    return {
        key(p): (p.GetParentFootprint().GetReference(), p.GetNumber(), p.GetNetname())
        for p in board.GetPads()
    }


def poses(board):
    return {
        f.GetReference(): (xy(f.GetPosition()), f.GetOrientationDegrees(), f.IsFlipped())
        for f in board.GetFootprints()
    }


items = list(b.GetTracks())
before = {key(o): record(o) for o in items}
pads = pins(b)
parts = poses(b)
assert len(before) == 7084 and len(pads) == 1078 and sum(f[2] for f in parts.values()) == 8


def movable(*objs):
    for o in objs:
        assert not o.IsLocked()
        changed.add(key(o))


changed = set()
for ref, x, y, angle, viax in (
    ("C42", 203.775, 21.55, 180, 203),
    ("C43", 208.225, 21.55, 0, 209),
    ("C44", 211.225, 21.55, 0, 212),
    ("C45", 216.70, 21.55, 0, 218),
    ("D2", 206.85, 25.40, 0, None),
    (
        "D3",
        210.32 if bad else 210.33,
        25.50 if bad else (25.32 if mode == "candidate" else 25.385),
        0,
        None,
    ),
    ("D4", 213.16 if bad else 213.14, 25.4, 0, None),
    ("D5", 216.42, 25.18, 0, None),
):
    fp = b.FindFootprintByReference(ref)
    assert fp.IsFlipped() and not fp.IsLocked()
    sig = fp.FindPadByNumber("1")
    ret = fp.FindPadByNumber("2")
    (line,) = [
        o
        for o in items
        if o.GetLayer() == k.B_Cu
        and not isinstance(o, k.PCB_VIA)
        and o.GetEnd() == sig.GetPosition()
    ]
    (link,) = [
        o
        for o in items
        if o.GetLayer() == k.B_Cu
        and not isinstance(o, k.PCB_VIA)
        and o.GetStart() == ret.GetPosition()
    ]
    movable(line, link)
    fp.SetOrientationDegrees(angle)
    fp.SetPosition(pt(x, y))
    parts[ref] = (xy(pt(x, y)), float(angle), True)
    line.SetEnd(sig.GetPosition())
    link.SetStart(ret.GetPosition())
    if viax:
        link.SetEnd(pt(viax, 21))
    if ref == "C42":
        fp.Reference().SetPosition(pt(201, 21.55))
    if ref == "D4":
        (v,) = [v for v in items if isinstance(v, k.PCB_VIA) and v.GetPosition() == link.GetEnd()]
        assert v.GetPosition() == pt(213.05, 25.40) and v.GetNetname() == "selv_gnd"
        movable(v)
        v.SetPosition(pt(213.4, 25.35))
        link.SetEnd(v.GetPosition())

# Verify the exact topology before replacing the redundant branch. The
# second via also touches the interior of the direct front segment.
clk = [o for o in items if o.GetNetname() == "RTD_SCK"]
a, b0, c = pt(206.1, 26.1), pt(210.1, 26.1), pt(212.1, 26.1)


def node(p):
    (via,) = [o for o in clk if isinstance(o, k.PCB_VIA) and o.GetPosition() == p]
    return via


def edge(layer, p, q):
    (trace,) = [
        o
        for o in clk
        if not isinstance(o, k.PCB_VIA)
        and o.GetLayer() == layer
        and o.GetStart() == p
        and o.GetEnd() == q
    ]
    assert trace.GetWidth() == 150000
    return trace


left = edge(k.F_Cu, a, pt(198.5, 26.1))
middle = edge(k.In2_Cu, a, b0)
right = edge(k.F_Cu, pt(213.9, 26), b0)
bridge = edge(k.B_Cu, b0, c)
v1, v2, v3 = node(a), node(b0), node(c)
assert right.GetEffectiveShape(k.F_Cu).Collide(v3.GetEffectiveShape(k.F_Cu))
movable(left, middle, right, v1, v2)
assert not bridge.IsLocked() and not v3.IsLocked()
removed = {key(bridge), key(v3)}
p, q = (pt(206.1, 26.63), pt(210.1, 26.63)) if bad else (pt(206.1, 26.60), pt(210.12, 26.48))
if mode == "candidate":
    q = pt(209.68, 26.41)
    # Retain the sense via endpoints. Bend the existing three segments
    # away from the new clock antipad without adding a via.
    for o in items:
        if (
            o.GetNetname() != "rtd_sense_n_ext"
            or o.GetLayer() != k.F_Cu
            or isinstance(o, k.PCB_VIA)
        ):
            continue
        for start, end in (
            (pt(209.3, 26.1), pt(208.92, 26.1)),
            (pt(209.3, 26.5), pt(208.92, 26.85)),
        ):
            if o.GetStart() == start:
                movable(o)
                o.SetStart(end)
            if o.GetEnd() == start:
                movable(o)
                o.SetEnd(end)
v1.SetPosition(p)
v2.SetPosition(q)
left.SetStart(p)
middle.SetStart(p)
middle.SetEnd(q)
right.SetEnd(q)
b.Delete(bridge)
b.Delete(v3)
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
filler = k.ZONE_FILLER(b)
assert filler.Fill(b.Zones())
assert k.SaveBoard(str(src), b)
out = k.LoadBoard(str(src))
after = {key(o): record(o) for o in out.GetTracks()}
assert pins(out) == pads and poses(out) == parts
assert after.keys() == before.keys() - removed and len(changed) == (
    25 if mode == "candidate" else 22
)
for uid, val in after.items():
    assert before[uid][:3] == val[:3]
    assert (before[uid] != val) == (uid in changed)
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
