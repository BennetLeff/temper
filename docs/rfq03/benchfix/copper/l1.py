"""L1 footprint correction: TDK B82726S22*3A020 drawing (5/26) p.3 has the pin rows 19.5 +/-0.5 mm
apart; 25 +/-0.5 mm is the base width. Pads 1/2 stay, pads 3/4 move from y=56 to y=50.5.
All four holes grow from 2.5 to 3.0 mm for the +/-0.5 mm pitch tolerance; the 4.0 mm pads stay.
Run with KiCad's Python in the project directory, after edit.py and after source.patch has
corrected candidate-libs/temper.pretty (the board footprint is copied from that file)."""

from pathlib import Path

import pcbnew as p

assert Path(".review").is_file()
path = Path("section.kicad_pcb").absolute()
assert p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
p.KIID.SeedGenerator(901)
b = p.LoadBoard(str(path))


def V(x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def at(v):
    return round(p.ToMM(v.x), 4), round(p.ToMM(v.y), 4)


f = b.FindFootprintByReference("L1")
assert at(f.GetPosition()) == (232.0, 31.0) and f.GetOrientationDegrees() == 0
lib = p.FootprintLoad(str(path.parent / "candidate-libs/temper.pretty"), "B82726S2_ReviewOnly")
lib.SetPosition(f.GetPosition())

source = {q.GetNumber(): q for q in lib.Pads()}
assert {n: at(q.GetPosition()) for n, q in source.items()} == {
    "1": (232.0, 31.0),
    "2": (242.0, 31.0),
    "3": (242.0, 50.5),
    "4": (232.0, 50.5),
}
for q in f.Pads():
    want = (242.0, 56.0) if q.GetNumber() == "3" else (232.0, 56.0) if q.GetNumber() == "4" else at(q.GetPosition())
    assert at(q.GetPosition()) == want and at(q.GetDrillSize()) == (2.5, 2.5)
    new = source[q.GetNumber()]
    assert at(new.GetDrillSize()) == (3.0, 3.0) and at(new.GetSize()) == at(q.GetSize())
    q.SetPosition(new.GetPosition())
    q.SetDrillSize(new.GetDrillSize())


def shapes(footprint):
    return sorted(
        (g for g in footprint.GraphicalItems() if g.GetClass() == "PCB_SHAPE"),
        key=lambda g: (g.GetLayer(), at(g.GetStart()), at(g.GetEnd())),
    )


mine, theirs = shapes(f), shapes(lib)
assert [g.GetLayer() for g in mine] == [g.GetLayer() for g in theirs] and len(mine) == 12
for layer in (p.F_Fab, p.F_SilkS, p.F_CrtYd):
    old = [g for g in mine if g.GetLayer() == layer]
    new = [g for g in theirs if g.GetLayer() == layer]
    # Pair each side with its replacement by direction and by which edge of the rectangle it is.
    def edge(g, group):
        xs = [v for e in group for v in (at(e.GetStart())[0], at(e.GetEnd())[0])]
        ys = [v for e in group for v in (at(e.GetStart())[1], at(e.GetEnd())[1])]
        (x0, y0), (x1, y1) = at(g.GetStart()), at(g.GetEnd())
        if x0 == x1:
            return "left" if x0 == min(xs) else "right"
        return "top" if y0 == min(ys) else "bottom"

    replacement = {edge(g, new): g for g in new}
    edges = [edge(g, old) for g in old]
    assert sorted(edges) == ["bottom", "left", "right", "top"] == sorted(replacement)
    for g, name in zip(old, edges):
        g.SetStart(replacement[name].GetStart())
        g.SetEnd(replacement[name].GetEnd())
f.SetLibDescription(lib.GetLibDescription())
assert at(f.Value().GetPosition()) == (237.0, 60.2)
f.Value().SetPosition(V(237.0, 54.7))

# Two 1.0 mm tails started on the old pads (l_filt on F.Cu to C3/PS1, n_filt on B.Cu to PS1/C4).
# Carry each to its new pad. The line current itself runs in the l_filt B.Cu and n_filt F.Cu pours.
for net, layer, x in (("l_filt", p.F_Cu, 232.0), ("n_filt", p.B_Cu, 242.0)):
    track = p.PCB_TRACK(b)
    track.SetStart(V(x, 50.5))
    track.SetEnd(V(x, 56.0))
    track.SetWidth(p.FromMM(1.0))
    track.SetLayer(layer)
    track.SetNet(b.FindNet(net))
    b.Add(track)

# n_filt: pad 4 now reaches into the F.Cu pour. Raise the pour's top edge beside L1 from y=40 to 36;
# the fill itself keeps the rule clearances to l_f, ac_n_in and pad 4.
(zone,) = [z for z in b.Zones() if z.GetZoneName().startswith("n_filt")]
outline = zone.Outline()
moved = 0
for i in range(outline.TotalVertices()):
    if at(outline.CVertex(i)) in ((246.0, 40.0), (226.0, 40.0)):
        outline.SetVertex(i, V(at(outline.CVertex(i))[0], 36.0))
        moved += 1
assert moved == 2
zone.HatchBorder()

assert p.SaveBoard(str(path), b)
print("L1 pads 3/4 moved to y=50.5, holes 3.0 mm; outline, courtyard, silk and pour updated")
