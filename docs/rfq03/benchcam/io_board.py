"""Serialize native coordinates in nm. Only the negative test saves a private board copy."""

import sys
import pcbnew as p
from pathlib import Path

assert __debug__ and Path(".cam-scratch").is_file()
assert p.GetSettingsManager().LoadProject(str(Path("section.kicad_pro").absolute()), True)
b = p.LoadBoard(str(Path("section.kicad_pcb").absolute()))
if sys.argv[1:] == ["--negative"]:
    pad = b.FindFootprintByReference("U88").FindPadByNumber("6")
    assert pad.GetNetname() == "ct_active"
    pad.SetNet(b.FindNet("v3v3"))
    path = Path("wrong.kicad_pcb").absolute()
    assert not path.exists() and p.SaveBoard(str(path), b)
    b = p.LoadBoard(str(path))
    assert b.FindFootprintByReference("U88").FindPadByNumber("6").GetNetname() == "v3v3"
else:
    assert len(sys.argv) == 1
for f in sorted(b.GetFootprints(), key=lambda a: a.GetReference()):
    print(
        "f",
        f.GetReference(),
        f.GetValue(),
        f.GetFPIDAsString(),
        f.GetPosition().x,
        f.GetPosition().y,
        f.GetOrientationDegrees(),
        f.IsFlipped(),
        f.IsDNP(),
        f.IsBoardOnly(),
        f.IsExcludedFromBOM(),
        f.GetAttributes(),
        sep="\t",
    )
    for a in f.Pads():
        print(
            "p",
            f.GetReference(),
            a.GetNumber(),
            a.GetPosition().x,
            a.GetPosition().y,
            a.GetSize().x,
            a.GetSize().y,
            a.GetDrillSize().x,
            a.GetDrillSize().y,
            a.GetOrientationDegrees(),
            a.GetNetname(),
            a.GetAttribute(),
            a.GetShape(),
            a.IsOnLayer(p.F_Paste),
            a.GetOffset().x,
            a.GetOffset().y,
            sep="\t",
        )
for t in b.GetTracks():
    if isinstance(t, p.PCB_VIA):
        print(
            "v",
            t.GetPosition().x,
            t.GetPosition().y,
            t.GetDrillValue(),
            t.GetWidth(p.F_Cu),
            t.GetNetname(),
            sep="\t",
        )
    else:
        print("t", t.GetLayerName(), t.GetWidth(), t.GetNetname(), sep="\t")
