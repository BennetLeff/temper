"""Controlled In4 and underside variants, always derived directly from U92."""

import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
(mode,) = sys.argv[1:]
c = {"narrow": 195, "pour": 190, "offset": 190, "moved": None, "final": 190}[mode]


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


src = Path("controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(src.with_suffix(".kicad_pro")), True)
b = k.LoadBoard(str(src))

before = vias(b)
assert len(before) == 1329 and sum(f.IsFlipped() for f in b.GetFootprints()) == 8
traces = locked(b)
nets = pad_nets(b)
changed = set()
if mode in {"moved", "offset", "final"}:

    def pt(x, y):
        return k.VECTOR2I(round(x * 1e6), round(y * 1e6))

    for ref, x, y in (
        ("C42", 205.225, 21.41),
        ("C43", 208.225, 21.41),
        ("C44", 211.225, 21.41),
        ("C45", 214.225, 21.41),
        ("D2", 206.85, 25.07),
        ("D3", 210.28, 25.15),
        ("D4", (212.91 if mode == "offset" else 212.89), (25.1 if mode == "offset" else 25.055)),
        ("D5", 216.30, 25.15),
    ):
        fp = b.FindFootprintByReference(ref)
        sig = fp.FindPadByNumber("1")
        ret = fp.FindPadByNumber("2")
        (line,) = [
            o
            for o in b.GetTracks()
            if o.GetLayer() == k.B_Cu
            and not isinstance(o, k.PCB_VIA)
            and o.GetEnd() == sig.GetPosition()
        ]
        (link,) = [
            o
            for o in b.GetTracks()
            if o.GetLayer() == k.B_Cu
            and not isinstance(o, k.PCB_VIA)
            and o.GetStart() == ret.GetPosition()
        ]
        assert not any(o.IsLocked() for o in (line, link, fp))
        fp.SetPosition(pt(x, y))
        line.SetEnd(sig.GetPosition())
        link.SetStart(ret.GetPosition())
        if ref in ("D3", "D4"):
            (via,) = [
                o
                for o in b.GetTracks()
                if isinstance(o, k.PCB_VIA) and o.GetPosition() == link.GetEnd()
            ]
            assert via.GetNetname() == "selv_gnd" and not via.IsLocked()
            assert via.GetPosition() == (pt(209.9, 24.4) if ref == "D3" else pt(212.9, 25.4))
            changed.add(via.m_Uuid.AsString())
            via.SetPosition(pt(210, 24.30) if ref == "D3" else pt(213.05, 25.40))
            link.SetEnd(via.GetPosition())

if c is not None:
    z = k.ZONE(b)
    z.SetLayer(k.In4_Cu)
    z.SetNet(b.FindNet("selv_gnd"))
    z.SetAssignedPriority(1)
    z.SetZoneName("J3_RETURN")
    z.SetPadConnection(k.ZONE_CONNECTION_THT_THERMAL)
    z.SetMinThickness(280000)
    z.SetThermalReliefGap(300000)
    z.SetThermalReliefSpokeWidth(400000)
    z.SetLocalClearance(c * 1000)
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in [(204.84, 21.89), (215.16, 21.89), (215.16, 24.8), (204.84, 24.8)]:
        ol.Append(round(x * 1e6), round(y * 1e6))
    b.Add(z)
for zone in b.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
filler = k.ZONE_FILLER(b)
assert filler.Fill(b.Zones())
assert k.SaveBoard(str(src), b)

loaded = k.LoadBoard(str(src))
after = vias(loaded)
assert after.keys() == before.keys() and pad_nets(loaded) == nets and locked(loaded) == traces
assert {u for u in before if after[u] != before[u]} == changed
for u in changed:
    assert after[u][0] == before[u][0] and after[u][3:] == before[u][3:]
assert loaded.BuildConnectivity()
graph = loaded.GetConnectivity()
graph.RecalculateRatsnest()
assert graph.GetUnconnectedCount(False) == 0
