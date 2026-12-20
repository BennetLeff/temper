"""Delete one segment in memory and query KiCad on the saved fill. No save or refill."""

from pathlib import Path

import pcbnew as p

here = Path("section.kicad_pcb").absolute()
assert __debug__ and p.GetSettingsManager().LoadProject(str(here.with_suffix(".kicad_pro")))
b = p.LoadBoard(str(here))
segments = [
    t
    for t in b.GetTracks()
    if t.GetNetname() == "l_filt"
    and t.GetLayer() == p.B_Cu
    and t.GetWidth() == 400000
    and tuple(t.GetStart()) == (112600000, 16100000)
    and tuple(t.GetEnd()) == (139000000, 16100000)
]
assert len(segments) == 1
pads = [x for x in b.GetPads() if x.GetNetname() == "l_filt"]


def name(x):
    return x.GetParentFootprint().GetReference() + "." + x.GetNumber()


(line,) = [x for x in pads if name(x) == "L1.4"]
studs = [x for x in pads if name(x) in ("J14.1", "TP39.1")]
assert len(studs) in (1, 4)

for action in ("saved", "cut"):
    if action == "cut":
        b.Delete(segments[0])
    assert b.BuildConnectivity()
    g = b.GetConnectivity()
    g.RecalculateRatsnest()
    related = {i.m_Uuid.AsString() for i in g.GetConnectedItems(line)}
    n = sum(x.m_Uuid.AsString() in related for x in studs)
    print(
        f"{action} {name(line)} to {name(studs[0])} reaches {n}/{len(studs)} lands, opens={g.GetUnconnectedCount(False)}"
    )
