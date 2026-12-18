"""Apply endpoint-preserving moves to a fresh, disposable U357 board."""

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
assert len(tracks)==7029 and len(pads)==1078
assert sum(z.GetZoneName().startswith("RTD_CLOCK_") for z in b.Zones()) == 29
moves = {("selv_gnd", 207030000, 24980000): (207030000, 24993000)}
moves["RTD_SCK", 209696000, 26593000] = (209678000,26607000)
moves["rtd_sense_n_ext",213800000,24967000] = (213800000,24981000)
moves["RTD_SCK",213820000,25990000] = (213820000,25986000)
moves_by_part = [
    ("J3", (206250000, 23561875), 0, 9000),
    ("C44", (211845000, 21610000), 0, 4000),
    ("C43", (208845000, 21610000), 0, 4000),
    ("D3", (210350000, 25513000), 0, 12000),
]
for ref, origin, dx, dy in moves_by_part:
    part = b.FindFootprintByReference(ref)
    name, old, flipped, angle, locked = parts[uid(part)]
    assert old == origin and flipped == (ref != "J3") and not locked
    for pad in part.Pads():
        net, num, (x, y) = pads[uid(pad)]
        moves[net, x, y] = (x + dx, y + dy)
        pads[uid(pad)] = (net, num, (x + dx, y + dy))
    pos = (old[0] + dx, old[1] + dy)
    part.SetPosition(k.VECTOR2I(*pos))
    parts[uid(part)] = (name, pos, flipped, angle, locked)
assert len(moves)==14
changed = set()
used = set()
for t in b.GetTracks():
    net, locked, spec, a, z = tracks[uid(t)]
    start, end = moves.get((net, *a), a), moves.get((net, *z), z)
    if (start, end) == (a, z):
        continue
    assert not locked and (t.GetClass() == "PCB_TRACK" or net in ("RTD_SCK", "selv_gnd"))
    t.SetStart(k.VECTOR2I(*start))
    t.SetEnd(k.VECTOR2I(*end))
    tracks[uid(t)] = (net, locked, spec, start, end)
    used.update((net, *p) for p in (a, z) if (net, *p) in moves)
    changed.add(uid(t))
assert len(changed)==23 and used==moves.keys()
for zone in b.Zones():
    if zone.GetZoneName()=="J3_RETURN":
        assert not zone.IsLocked()
        zone.Move(k.VECTOR2I(0,49000))
    if not zone.GetIsRuleArea():
        zone.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert api["inventory"](out) == tracks and api["fixed"](out) == (parts, pads)
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
