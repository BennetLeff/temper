"""Apply endpoint-preserving moves to a fresh, disposable U168 board."""

import runpy
import sys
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
moves = {}
variant = sys.argv[1]
assert variant in ("miss", "balanced")
moves_by_part = [
    ("J3", (206250000, 23543875), 0, 20000),
    ("D3", (210330000, 25474000), 0, 40000),
] if variant == "miss" else [
    ("J3", (206250000, 23543875), 0, 5000),
    ("D3", (210330000, 25474000), 10000, 19000),
    ("D4", (213140000, 25432000), 15000, 0),
    ("C44", (211845000, 21610000), 0, -6000),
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
assert len(moves) == (6 if variant == "miss" else 10)
changed = set()
used = set()
for t in b.GetTracks():
    net, locked, spec, a, z = tracks[uid(t)]
    start, end = moves.get((net, *a), a), moves.get((net, *z), z)
    if (start, end) == (a, z):
        continue
    assert not locked and t.GetClass() == "PCB_TRACK"
    t.SetStart(k.VECTOR2I(*start))
    t.SetEnd(k.VECTOR2I(*end))
    tracks[uid(t)] = (net, locked, spec, start, end)
    used.update((net, *p) for p in (a, z) if (net, *p) in moves)
    changed.add(uid(t))
assert used == moves.keys() and len(changed) == (13 if variant == "miss" else 15)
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
