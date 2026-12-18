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
moves = {("selv_gnd", 207050000, 24950000): (207030000, 24980000)}
moves["rtd_sense_n_ext", 213800000, 24955000] = (213800000, 24967000)
moves_by_part = [
    ("J3", (206250000, 23548875), 0, 13000),
    ("C44", (211845000, 21604000), 0, 6000),
    ("D3", (210340000, 25493000), 10000, 20000),
    ("D4", (213155000, 25432000), 15000, 0),
]
moves["RTD_SCK", 209696000, 26570000] = (209696000, 26593000)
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
assert len(moves) == 13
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
assert used == moves.keys() and len(changed) == 22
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
