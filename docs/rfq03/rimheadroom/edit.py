"""Apply just the three selected B.Cu vertex moves on a U324 scratch board."""
import runpy
from pathlib import Path
import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
api = runpy.run_path("../adapters/items.py")
before = api["inventory"](b), api["fixed"](b)
tracks, fixed = before
moves = {(181370000,29910000):(181395000,29910000),
         (184345000,33900000):(184365000,33900000),
         (184065000,35100000):(184050000,35100000)}
counts = {v:0 for v in moves}
changed = 0
for t in b.GetTracks():
    key = api["uid"](t)
    net, locked, spec, a, z = tracks[key]
    if a not in moves and z not in moves:
        continue
    assert net == "RIM_SENSE" and not locked and spec == (k.B_Cu,150000)
    assert t.GetClass() == "PCB_TRACK"
    for v in (a,z):
        if v in counts:
            counts[v] += 1
    a, z = moves.get(a,a), moves.get(z,z)
    t.SetStart(k.VECTOR2I(*a))
    t.SetEnd(k.VECTOR2I(*z))
    tracks[key] = net, locked, spec, a, z
    changed += 1
assert changed == 5 and set(counts.values()) == {2}
for z in b.Zones():
    if not z.GetIsRuleArea():
        z.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(path), b)
out = k.LoadBoard(str(path))
assert (api["inventory"](out), api["fixed"](out)) == before
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
