"""Lead-fit holes and two silkscreen marks. No pad, track or zone outline changes.
Drill sizes and the new silk items are copied from the patched candidate-libs footprints
(source.patch), so board and library agree. Run with KiCad's Python in the project
directory, after l1.py."""

from pathlib import Path

import pcbnew as p

assert Path(".review").is_file()
path = Path("section.kicad_pcb").absolute()
assert p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
p.KIID.SeedGenerator(902)
b = p.LoadBoard(str(path))

# ref: (hole before, hole after). PS2 keeps its holes; it only gains silk.
HOLES = {
    "Q2": (1.5, 1.8), "Q3": (1.5, 1.8), "Q5": (1.5, 1.8), "Q6": (1.5, 1.8),
    "J1": (1.3, 1.4), "J6": (1.4, 1.5), "J12": (0.95, 1.0), "PS1": (1.5, 1.9),
    "PS2": (1.6, 1.6), "U70": (1.0, 1.15),
}
SILK = {"PS2": 3, "U70": 2}  # silk items added per footprint


def mm(v):
    return round(p.ToMM(v), 4)


def xy(v):
    return mm(v.x), mm(v.y)


def silk_key(item):
    box = item.GetBoundingBox()
    return item.GetClass(), mm(box.GetLeft()), mm(box.GetTop()), mm(box.GetRight()), mm(box.GetBottom())


def silk(footprint):
    return [g for g in footprint.GraphicalItems() if g.GetLayer() == p.F_SilkS]


for ref, (before, after) in HOLES.items():
    f = b.FindFootprintByReference(ref)
    fpid = f.GetFPID()
    library = path.parent / "candidate-libs" / (str(fpid.GetLibNickname()) + ".pretty")
    lib = p.FootprintLoad(str(library), str(fpid.GetLibItemName()))
    lib.SetPosition(f.GetPosition())
    lib.SetOrientationDegrees(f.GetOrientationDegrees())
    source = {q.GetNumber(): q for q in lib.Pads() if q.GetNumber()}
    for q in f.Pads():
        if not q.GetNumber():
            continue
        new = source[q.GetNumber()]
        assert xy(q.GetPosition()) == xy(new.GetPosition()) and xy(q.GetSize()) == xy(new.GetSize()), ref
        assert xy(q.GetDrillSize()) == (before, before), (ref, xy(q.GetDrillSize()))
        assert xy(new.GetDrillSize()) == (after, after), (ref, xy(new.GetDrillSize()))
        q.SetDrillSize(new.GetDrillSize())
    f.SetLibDescription(lib.GetLibDescription())
    f.SetKeywords(lib.GetKeywords())
    have = {silk_key(g) for g in silk(f)}
    added = [g for g in silk(lib) if silk_key(g) not in have]
    assert len(added) == SILK.get(ref, 0), (ref, [silk_key(g) for g in added])
    for item in added:
        copy = item.Duplicate()
        f.Add(copy)
        assert silk_key(copy) == silk_key(item)

assert p.SaveBoard(str(path), b)
print("holes: Q2/Q3/Q5/Q6 1.8, J1 1.4, J6 1.5, J12 1.0, PS1 1.9, U70 1.15 mm; pin 1 marks on U70 and PS2; PS2 outline")
