"""Apply the backside edits to a marked disposable copy of the combined trial."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
xy, uid = api["xy"], api["uid"]
tracks = api["inventory"](b)
parts, pads = api["fixed"](b)
assert len(tracks) == 7022 and len(pads) == 1078
assert sum(z.GetZoneName().startswith("RTD_CLOCK_") for z in b.Zones()) == 29
moves = {}
for ref, x0, delta in [
    ("C42", 203775000, 550000),
    ("C43", 208225000, 620000),
    ("C44", 211225000, 620000),
]:
    part = b.FindFootprintByReference(ref)
    name, old, *pose = parts[uid(part)]
    assert part.IsFlipped() and not part.IsLocked() and old == (x0, 21610000)
    for pad in part.Pads():
        net, num, (x, y) = pads[uid(pad)]
        moves[net, x, y] = (x + delta, y)
        pads[uid(pad)] = (net, num, (x + delta, y))
    part.SetPosition(part.GetPosition() + k.VECTOR2I(delta, 0))
    parts[uid(part)] = (name, xy(part.GetPosition()), *pose)
moves["selv_gnd", 217400000, 25250000] = (217400000, 24550000)
assert len(moves) == 7
changed = []
pinned = set()
for t in b.GetTracks():
    net, locked, spec, a, z = tracks[uid(t)]
    if (
        isinstance(t, k.PCB_VIA)
        and net == "selv_gnd"
        and a[1] == 21000000
        and a[0] in (203000000, 209000000, 212000000)
    ):
        assert locked
        pinned.add(a)
    start, end = moves.get((net, *a), a), moves.get((net, *z), z)
    if (start, end) == (a, z):
        continue
    assert not locked
    if isinstance(t, k.PCB_VIA):
        assert spec == (k.F_Cu, k.B_Cu, 300000, 600000) and a == (217400000, 25250000)
        t.SetPosition(k.VECTOR2I(*start))
        changed.append("via")
    else:
        assert spec == (k.B_Cu, 400000 if net == "selv_gnd" else 300000)
        t.SetStart(k.VECTOR2I(*start))
        t.SetEnd(k.VECTOR2I(*end))
        changed.append("track")
    tracks[uid(t)] = (net, locked, spec, start, end)
assert len(pinned) == 3 and changed.count("track") == 7 and changed.count("via") == 1
for zone in b.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert api["inventory"](out) == tracks and api["fixed"](out) == (parts, pads)
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
