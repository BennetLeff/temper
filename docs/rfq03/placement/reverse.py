"""Independent two-sided sensor entry study on a scratch copy of via-centered R8."""

import math
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
path = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(path))
assert not any(f.IsFlipped() for f in b.GetFootprints())


def vias(board):
    return {
        o.m_Uuid.AsString(): (
            o.GetNetname(),
            o.GetStart().x,
            o.GetStart().y,
            o.IsLocked(),
            o.GetDrillValue(),
            o.GetWidth(o.TopLayer()),
            o.TopLayer(),
            o.BottomLayer(),
        )
        for o in board.GetTracks()
        if isinstance(o, k.PCB_VIA)
    }


def locked(board):
    return {
        o.m_Uuid.AsString(): (
            o.GetNetname(),
            o.GetLayer(),
            o.GetWidth(),
            o.GetStart().x,
            o.GetStart().y,
            o.GetEnd().x,
            o.GetEnd().y,
        )
        for o in board.GetTracks()
        if not isinstance(o, k.PCB_VIA) and o.IsLocked()
    }


def pad_nets(board):
    return {
        p.m_Uuid.AsString(): (p.GetParentFootprint().GetReference(), p.GetNumber(), p.GetNetname())
        for p in board.GetPads()
    }


before = vias(b)
locked_traces = locked(b)
original_pads = pad_nets(b)
assert len(before) == 1326 and len(original_pads) == 1078
j = b.FindFootprintByReference("J3")
rows = ["part\tX\tY\tangle_deg\tJ3_pin\tsignal_center_distance_mm"]
for i in range(4):
    pin = j.FindPadByNumber(str(i + 1))
    for name, x, y, angle in (
        (f"C{42 + i}", [205.225, 208.225, 211.225, 214.225][i], 21.55, 0),
        (f"D{2 + i}", [206.85, 210.20, 212.78, 216.2][i], 25.15, 0),
    ):
        f = b.FindFootprintByReference(name)
        assert not f.IsLocked()
        f.Flip(f.GetPosition(), k.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(angle)
        f.SetPosition(k.VECTOR2I(round(1e6 * x), round(1e6 * y)))
        if name in ("C42", "D4"):
            target = (202.15, 21.55) if name == "C42" else (212.70, 28.4)
            f.Reference().SetPosition(k.VECTOR2I(*(round(t * 1e6) for t in target)))
        sig = f.FindPadByNumber("1")
        assert sig.IsOnLayer(k.B_Cu) and sig.GetNetname() == pin.GetNetname()
        delta = sig.GetPosition() - pin.GetPosition()
        d = math.hypot(delta.x, delta.y) / 1e6
        rows.append(f"{name}\t{x:.3f}\t{y:.3f}\t{angle}\t{i + 1}\t{d:.6f}")
        assert d <= 3.0
        segment = k.PCB_TRACK(b)
        segment.SetLayer(k.B_Cu)
        segment.SetWidth(300000)
        segment.SetNet(pin.GetNet())
        segment.SetStart(pin.GetPosition())
        segment.SetEnd(sig.GetPosition())
        b.Add(segment)
        ret = f.FindPadByNumber("2")
        center = ret.GetPosition()
        if name.startswith("C"):
            via_site = k.VECTOR2I(center.x, 21000000)
        else:
            u, v = [(207.05, 24.95), (209.9, 24.4), (212.9, 25.4), (217.4, 25.25)][i]
            via_site = k.VECTOR2I(round(u * 1e6), round(v * 1e6))
            hole = k.PCB_VIA(b)
            hole.SetPosition(via_site)
            hole.SetWidth(600000)
            hole.SetDrill(300000)
            hole.SetLayerPair(k.F_Cu, k.B_Cu)
            hole.SetNet(ret.GetNet())
            b.Add(hole)
        if center != via_site:
            link = k.PCB_TRACK(b)
            link.SetLayer(k.B_Cu)
            link.SetWidth(400000)
            link.SetNet(ret.GetNet())
            link.SetStart(center)
            link.SetEnd(via_site)
            b.Add(link)
remove = set(
    "62e88041 c0f79c9c 4821c5f1 52e42708 290eaa92 237a8797 2f4946b1 a4385bc7 d7c812a5 286b20b2 f3e3487d 055fe84c 285bb122 9ca87070 571adfa5 bdeacd81 caa8d957 933997c6 d4dc9521 cc951a21".split()
)
for o in list(b.GetTracks()):
    uid = o.m_Uuid.AsString()[:8]
    if uid in remove:
        assert not o.IsLocked()
        if isinstance(o, k.PCB_VIA):
            assert uid == "62e88041"
            del before[o.m_Uuid.AsString()]
        b.Remove(o)
        remove.remove(uid)
    if uid == "b5f21bb6":
        assert not o.IsLocked()
        o.SetStart(k.VECTOR2I(207400000, 30300000))
    if uid == "ffa80bee":
        assert not o.IsLocked()
        o.SetEnd(k.VECTOR2I(207000000, 26200000))
    if uid == "f47c4a4a":
        assert not o.IsLocked()
        o.SetEnd(k.VECTOR2I(210500000, 27700000))
assert not remove
for zone in b.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
filler = k.ZONE_FILLER(b)
assert filler.Fill(b.Zones())
assert k.SaveBoard(str(path), b)
loaded = k.LoadBoard(str(path))
after = vias(loaded)
assert len(before) == 1325 and len(after) == 1329
assert before.items() <= after.items(), before.items() - after.items()
assert all(after[uid][0] == "selv_gnd" for uid in after.keys() - before.keys())
assert locked(loaded) == locked_traces and pad_nets(loaded) == original_pads
assert loaded.BuildConnectivity()
graph = loaded.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
Path("reverse.tsv").write_text("\n".join(rows) + "\n")
