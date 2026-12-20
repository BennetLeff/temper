"""Export plated holes from the saved native file, without flattening slot geometry."""

from pathlib import Path

import pcbnew as p

file = Path("section.kicad_pcb").resolve()
assert __debug__ and p.GetSettingsManager().LoadProject(str(file.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(file))
lines = []
for item in b.GetPads():
    w, h = item.GetDrillSize()
    if not w or item.GetAttribute() == p.PAD_ATTRIB_NPTH:
        continue
    assert item.GetAttribute() == p.PAD_ATTRIB_PTH
    if w != h:
        assert item.GetOrientationDegrees() % 90 == 0
        if item.GetOrientationDegrees() % 180:
            w, h = h, w
    name = item.GetParentFootprint().GetReference() + "." + item.GetNumber()
    lines.append((item.GetNetname() or "-", name, *item.GetPosition(), w, h))
for t in b.GetTracks():
    if isinstance(t, p.PCB_VIA):
        assert (t.TopLayer(), t.BottomLayer()) == (p.F_Cu, p.B_Cu)
        lines.append(
            (t.GetNetname() or "-", "via", *t.GetPosition(), t.GetDrillValue(), t.GetDrillValue())
        )
for line in sorted(lines):
    print(*line, sep="\t")
