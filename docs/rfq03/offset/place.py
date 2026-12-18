"""Move only the designated objects of a disposable copy of the U122 board."""

import runpy
import sys
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4" and Path(".scratch").is_file()
variant = sys.argv[1]
assert variant in ("control", "balanced")
chosen = variant == "balanced"
base = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(base.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(base))
tools = runpy.run_path("../adapters/items.py")
inventory, xy, uid = tools["inventory"], tools["xy"], tools["uid"]
before = inventory(b)
parts, pads = tools["fixed"](b)
assert len(before) == 7022 and len(pads) == 1078
centers = {}
for refs, dy in [
    (["C42", "C43", "C44", "C45"], 21000 if chosen else 40000),
    (["J3"], 40000 if chosen else 80000),
    (["D2", "D3", "D4", "D5"], 32000 if chosen else 110000),
]:
    for ref in refs:
        f = b.FindFootprintByReference(ref)
        assert not f.IsLocked()
        for p in f.Pads():
            x, y = xy(p.GetPosition())
            centers[p.GetNetname(), x, y] = dy
            pads[uid(p)] = (p.GetNetname(), p.GetNumber(), (x, y + dy))
        f.SetPosition(f.GetPosition() + k.VECTOR2I(0, dy))
        name, _, *pose = parts[uid(f)]
        parts[uid(f)] = (name, xy(f.GetPosition()), *pose)
assert len(centers) == 20
clock = ("RTD_SCK", 209720000, 26410000)
if chosen:
    centers["rtd_sense_n_ext", 213950000, 24812000] = 36000
    centers[clock] = 20000
bend = (
    {
        ("rtd_force_n", 217900000, 24175000): (214600000, 24550000),
        ("rtd_sense_p_ext", 207000000, 26200000): (207350000, 25650000),
    }
    if chosen
    else {}
)
for key in bend:
    centers[key] = 0
hits = dict.fromkeys(centers, 0)
moves = 0
for t in b.GetTracks():
    via = isinstance(t, k.PCB_VIA)
    if via:
        if chosen and (t.GetNetname(), *xy(t.GetPosition())) == clock:
            assert not t.IsLocked() and t.GetDrillValue() == 300000
            t.SetPosition(k.VECTOR2I(209696000, 26430000))
            moves += 1
        continue
    for get, setpoint in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
        p = get()
        key = t.GetNetname(), p.x, p.y
        if key in centers:
            assert not t.IsLocked()
            if key in bend:
                assert t.GetLayer() == k.F_Cu
                setpoint(k.VECTOR2I(*bend[key]))
            else:
                setpoint(p + k.VECTOR2I(-24000 if key == clock else 0, centers[key]))
            hits[key] += 1
assert all(hits.values()) and (sum(hits.values()), moves) == ((36, 1) if chosen else (28, 0))
expected = inventory(b)
assert expected.keys() == before.keys() and all(expected[i][:3] == before[i][:3] for i in expected)
for zone in b.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
assert k.ZONE_FILLER(b).Fill(b.Zones()) and k.SaveBoard(str(base), b)
out = k.LoadBoard(str(base))
assert inventory(out) == expected and tools["fixed"](out) == (parts, pads)
assert out.BuildConnectivity()
graph = out.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
