"""Apply endpoint-preserving moves to a fresh, disposable U193 board."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
uid = api["uid"]
tracks = api["inventory"](b)
parts, pads = api["fixed"](b)
assert len(tracks) == 7022 and len(pads) == 1078
assert sum(z.GetZoneName().startswith("RTD_CLOCK_") for z in b.Zones()) == 29
part = b.FindFootprintByReference("J12")
name, old, flipped, angle, locked = parts[uid(part)]
assert old == (181500000, 23425875) and not flipped and not locked
moves = {("v3v3", 93600000, 48600000): (93700000, 48600000)}
for pad in part.Pads():
    net, num, (x, y) = pads[uid(pad)]
    if num == "1":
        assert net == "RIM_SENSE"
        moves[net, x, y] = (x - 100000, y)
    else:
        assert net == "selv_gnd" and num in {"2", "3"}
    pads[uid(pad)] = (net, num, (x - 100000, y))
pos = (old[0] - 100000, old[1])
part.SetPosition(k.VECTOR2I(*pos))
parts[uid(part)] = (name, pos, flipped, angle, locked)
changed = []
for t in b.GetTracks():
    net, locked, spec, a, z = tracks[uid(t)]
    start, end = moves.get((net, *a), a), moves.get((net, *z), z)
    if (start, end) == (a, z):
        continue
    assert not locked
    if isinstance(t, k.PCB_VIA):
        assert spec == (k.F_Cu, k.B_Cu, 300000, 600000) and net == "v3v3"
        t.SetPosition(k.VECTOR2I(*start))
        changed.append("via")
    else:
        assert t.GetClass() == "PCB_TRACK"
        t.SetStart(k.VECTOR2I(*start))
        t.SetEnd(k.VECTOR2I(*end))
        changed.append(net)
    tracks[uid(t)] = (net, locked, spec, start, end)
assert sorted(changed) == ["RIM_SENSE", "RIM_SENSE", "v3v3", "v3v3", "via"]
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
