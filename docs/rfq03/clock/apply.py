"""Apply the selected routing trial to a private copy and check the reloaded board."""

import runpy
import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
(mode,) = sys.argv[1:]
assert mode in {"short", "edge", "candidate", "extended"}
src = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(src.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(src))


def xy(p):
    return (p.x, p.y)


def vec(x, y):
    return k.VECTOR2I(round(x * 1000000), round(y * 1000000))


def uid(o):
    return o.m_Uuid.AsString()


def state(o):
    via = isinstance(o, k.PCB_VIA)
    spec = (
        (o.TopLayer(), o.BottomLayer(), o.GetDrillValue(), o.GetWidth(o.TopLayer()))
        if via
        else (o.GetLayer(), o.GetWidth())
    )
    return (o.GetNetname(), o.IsLocked(), spec, xy(o.GetStart()), xy(o.GetEnd()))


def inventory(board):
    return {uid(o): state(o) for o in board.GetTracks()}


def fixed(board):
    return (
        {
            uid(o): (
                o.GetReference(),
                xy(o.GetPosition()),
                o.IsFlipped(),
                o.GetOrientationDegrees(),
                o.IsLocked(),
            )
            for o in board.GetFootprints()
        },
        {uid(p): (p.GetNetname(), p.GetNumber(), xy(p.GetPosition())) for p in board.GetPads()},
    )


old = inventory(b)
parts = fixed(b)
assert len(old) == 7089 and len(parts[1]) == 1078
if mode == "extended":
    runpy.run_path(str(Path(__file__).with_name("extend.py")))["extend"](b)
else:
    clock = {"short": (209.90, 26.25), "edge": (209.745, 26.39), "candidate": (209.72, 26.41)}[mode]
    d4 = (213.15, 24.94) if mode == "short" else (212.47, 24.22)
    moves = [
        ("rtd2_refin_n", (111.8, 40), (111.85, 39.995)),
        ("rtd_pan.low_window-inp", (192.1, 39.9), (192, 39.9)),
        ("rtd_pan.low_window-inp", (194.4, 37.6), (194.48, 37.6)),
        ("RTD_SCK", (209.68, 26.41), clock),
        ("selv_gnd", (213.4, 25.35), d4),
    ]
    bends = [
        ((110.9, 40.7), (110.9, 40.74)),
        ((112, 40.7), (112.15, 40.74)),
        ((112.5, 40.2), (112.61, 40.28)),
        ((112.5, 38.7), (112.61, 38.7)),
    ]

    def move(net, start, target, via):
        p, q = vec(*start), vec(*target)
        nv = nt = 0
        for o in b.GetTracks():
            if o.GetNetname() != net or (o.GetStart() != p and o.GetEnd() != p):
                continue
            assert not o.IsLocked()
            if isinstance(o, k.PCB_VIA):
                assert via and o.GetDrillValue() == 300000
                o.SetPosition(q)
                nv += 1
            else:
                assert via or o.GetLayer() == k.In2_Cu
                if o.GetStart() == p:
                    o.SetStart(q)
                else:
                    o.SetEnd(q)
                nt += 1
        assert nv == int(via) and nt == (1 if net == "selv_gnd" else 2)

    for net, start, target in moves:
        move(net, start, target, True)
    for start, target in bends:
        move("rtd2_force_p", start, target, False)
    # Move two shared runs apart without changing a via or the layer assignment.
    if mode == "candidate":
        for name, points in [
            (
                "rtd_sense_p_ext",
                [
                    (194, 56.1, 194.16, 55.94),
                    (198.4, 56.1, 198.4, 55.94),
                    (200.4, 56.1, 200.4, 56.00),
                    (201.43, 56.97, 201.49, 56.93),
                    (201.58, 57.04, 201.62, 57.018),
                    (201.73, 57.14, 201.79, 57.12),
                    (202.23, 57.14, 202.23, 57.12),
                ],
            ),
            (
                "UI_DC",
                [
                    (194.8, 56.6, 194.8, 56.65),
                    (199.4, 56.6, 199.4, 56.70),
                    (199.6, 56.6, 199.6, 56.72),
                ],
            ),
        ]:
            for x, y, tx, ty in points:
                move(name, (x, y), (tx, ty), False)
    # Use the same 1.65 mm In1 window and 0.195 mm clearance as the other RTD vias.
    base = next(z for z in b.Zones() if z.GetZoneName() == "J3_VIA_0")
    assert (
        base.GetAssignedPriority() == 1
        and base.GetLocalClearance() == 195000
        and base.GetNetname() == "selv_gnd"
    )
    assert base.Outline().Area() == 1650000**2 and base.IsOnLayer(k.In1_Cu)
    for i, (_, _, target) in enumerate(moves[:3]):
        z = base.Duplicate()
        z.SetZoneName("ANALOG_" + str(i))
        z.Move(vec(*target) - z.Outline().BBox().Centre())
        b.Add(z)
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
expected = inventory(b)
assert expected.keys() <= old.keys()
assert len(old) - len(expected) == (25 if mode == "extended" else 0)
assert (
    sum(old[u] != expected[u] for u in expected)
    == {"extended": 10, "candidate": 32, "short": 19, "edge": 19}[mode]
)
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(src), b)
out = k.LoadBoard(str(src))
assert fixed(out) == parts and inventory(out) == expected
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
