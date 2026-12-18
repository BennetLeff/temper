"""Apply the trial to a private copy of the centered R8. Distances in mm."""

import csv
import json
import math
import sys
from pathlib import Path

import pcbnew as k

here = Path(__file__).resolve().parent
assert k.GetBuildVersion() == "10.0.4" and Path("../.scratch").is_file()
src = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(src.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(src))
mode = sys.argv[1]
assert mode in {"trial", "control"}
moves = {"C43": (-0.26, 0.33), "C44": (-0.125, 0.33), "U36": (-0.15, 0)}


def pt(x, y):
    return k.VECTOR2I(round(float(x) * 1e6), round(float(y) * 1e6))


def xy(p):
    return p.x, p.y


def uid(o):
    return o.m_Uuid.AsString()


def track(o):
    return o.GetNetname(), o.GetLayer(), o.GetWidth(), xy(o.GetStart()), xy(o.GetEnd())


def identity(board):
    vias = {}
    traces = {}
    for o in board.GetTracks():
        if isinstance(o, k.PCB_VIA):
            vias[uid(o)] = (
                xy(o.GetPosition()),
                o.GetNetname(),
                o.GetDrillValue(),
                o.GetWidth(o.TopLayer()),
                o.TopLayer(),
                o.BottomLayer(),
                o.IsLocked(),
            )
        else:
            traces[uid(o)] = track(o)
    features = {}
    pads = {}
    for f in board.GetFootprints():
        r = f.GetReference()
        assert r not in features
        features[r] = (
            xy(f.GetPosition()),
            f.GetOrientationDegrees(),
            f.GetLayer(),
            f.GetValue(),
            f.GetFPIDAsString(),
            uid(f),
        )
        for p in f.Pads():
            pads[uid(p)] = (
                xy(p.GetPosition()),
                r,
                p.GetNumber(),
                p.GetNetname(),
                p.GetShape(),
                xy(p.GetSize()),
                xy(p.GetDrillSize()),
                p.GetOrientationDegrees(),
            )
    return features, pads, traces, vias


def coord(p):
    return [v / 1e6 for v in xy(p)]


def offsets(board):
    vias = [v for v in board.GetTracks() if isinstance(v, k.PCB_VIA)]
    result = {}
    for f in board.GetFootprints():
        r = f.GetReference()
        if r not in moves:
            continue
        for p in f.Pads():
            assert p.GetShape() == k.PAD_SHAPE_ROUNDRECT and p.GetOrientationDegrees() == 0
            x, y = coord(p.GetPosition())
            w, h = coord(p.GetSize())
            rad = p.GetRoundRectCornerRadius() / 1e6

            def gap(v, x=x, y=y, w=w, h=h, rad=rad):
                i, j = coord(v.GetPosition())
                dx = abs(x - i) - w / 2 + rad
                dy = abs(y - j) - h / 2 + rad
                return (
                    math.hypot(max(0, dx), max(0, dy))
                    + min(0, max(dx, dy))
                    - rad
                    - v.GetDrillValue() / 2e6
                )

            closest = min(vias, key=gap)
            result[r + "." + p.GetNumber()] = [
                round(gap(closest), 6),
                *coord(closest.GetPosition()),
                closest.GetNetname(),
            ]
    return result


def locked(board):
    return {
        uid(o): track(o) for o in board.GetTracks() if not isinstance(o, k.PCB_VIA) and o.IsLocked()
    }


base = k.LoadBoard(str(Path("../base/controller.kicad_pcb").resolve()))
initial = identity(base)
features, pads, traces, vias = identity(b)
assert initial[:2] == (features, pads) and initial[3] == vias
assert {key for key, value in initial[2].items() if traces.get(key) != value} == set(
    json.loads(Path("../base/trial.json").read_text())["affected"]
)
assert locked(base) == locked(b)
assert (len(features), len(pads), len(traces), len(vias)) == (347, 1078, 5758, 1326)
assert all(o[2] == 300000 for o in vias.values())
before = offsets(b)


def shifted(row, delta):
    x, y = row[0]
    return ((x + delta.x, y + delta.y), *row[1:])


for name, change in moves.items():
    delta = pt(*change)
    f = b.FindFootprintByReference(name)
    assert f and not f.IsLocked()
    features[name] = shifted(features[name], delta)
    for pad in f.Pads():
        pads[uid(pad)] = shifted(pads[uid(pad)], delta)
    f.Move(delta)

objects = {uid(o): o for o in b.GetTracks()}
with (here / "tracks.tsv").open() as stream:
    rows = list(csv.reader(stream, delimiter="\t"))[1:]
assert len(rows) == len({row[0] for row in rows}) == 28
for ident, net, x, y, a, c, u, v, m, n in rows:
    o = objects[ident]
    original = traces[ident]
    assert not o.IsLocked()
    assert original == (net, k.F_Cu, o.GetWidth(), xy(pt(x, y)), xy(pt(a, c)))
    if mode == "control":
        continue
    if u == "-":
        assert v == m == n == "-"
        b.Remove(o)
        del traces[ident]
    else:
        start, end = pt(u, v), pt(m, n)
        assert start != end
        o.SetStart(start)
        o.SetEnd(end)
        traces[ident] = (*original[:3], xy(start), xy(end))
expected = features, pads, traces, vias
assert identity(b) == expected
if mode == "trial":
    assert len(traces) == 5752
    for zone in b.Zones():
        if not zone.GetIsRuleArea():
            zone.UnFill()
    filler = k.ZONE_FILLER(b)
    assert filler.Fill(b.Zones())
out = src.parent / "result" / src.name
assert k.SaveBoard(str(out), b)
loaded = k.LoadBoard(str(out))
assert identity(loaded) == expected and locked(loaded) == locked(base)
if mode == "trial":
    assert loaded.BuildConnectivity()
    graph = loaded.GetConnectivity()
    graph.RecalculateRatsnest()
    assert graph.GetUnconnectedCount(False) == 0
    after = offsets(loaded)
    assert {p for p, v in before.items() if v[0] < 0} == {"C44.1", "U36.3", "U36.4"}
    assert {p for p, v in after.items() if v[0] < 0} == {"U36.3", "U36.4"}
    assert len(after) == 9
    report = {
        "before": before,
        "after": after,
        "moves": moves,
        "tracks": len(traces),
        "vias": len(vias),
        "pads": len(pads),
    }
    Path("report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
print(mode, "checked", len(traces), "traces,", len(vias), "vias and", len(pads), "pads", flush=True)
