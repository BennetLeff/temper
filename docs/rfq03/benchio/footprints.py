"""Check actual KiCad footprint attributes and courtyards on the saved board."""

from pathlib import Path

import pcbnew as p

assert __debug__ and Path(".review").is_file()
board = p.LoadBoard(str(Path("section.kicad_pcb").absolute()))
items = {f.GetReference(): f for f in board.GetFootprints()}
assert len(items) == 566
assert {r for r, f in items.items() if f.IsDNP()} == {"C208"}
symbols = Path("section.kicad_sch").read_text()
assert symbols.count("(dnp yes)") == 1
assert any(
    'lib_id "Native21:Part_C208"' in line and "(dnp yes)" in line for line in symbols.splitlines()
)
base = Path(__file__).resolve().parent
added = set()


def verify(ref, x, y, angle, side, probe=False):
    f = items[ref]
    assert ref not in added
    added.add(ref)
    assert f.IsFlipped() == (side == "B"), ref
    assert f.GetPosition() == p.VECTOR2I(p.FromMM(float(x)), p.FromMM(float(y))), ref
    assert f.GetOrientationDegrees() % 360 == int(angle) % 360, ref
    assert f.IsBoardOnly() == probe and f.IsExcludedFromBOM() == probe, ref
    assert f.GetCourtyard(p.B_CrtYd if f.IsFlipped() else p.F_CrtYd).OutlineCount() > 0, ref


for row in (base / "moves.tsv").read_text().splitlines():
    verify(*row.split(), "F")
for row in (base / "probes.tsv").read_text().splitlines():
    ref, net, x, y, side, _ = row.split()
    verify(ref, x, y, 180 if side == "B" else 0, side, True)
    (pad,) = items[ref].Pads()
    assert pad.GetNetname() == net and pad.GetPosition() == items[ref].GetPosition()
    assert pad.IsOnLayer(p.B_Cu if side == "B" else p.F_Cu)
assert len(added) == 30
for layer in (p.F_CrtYd, p.B_CrtYd):
    shapes = {r: f.GetCourtyard(layer) for r, f in items.items()}
    for ref in sorted(added):
        shape = shapes[ref]
        if shape.OutlineCount():
            for other, candidate in shapes.items():
                if other != ref and candidate.OutlineCount():
                    assert not shape.Collide(candidate, 0), (ref, other)
print("20 devices and 10 board-only pads match. C208 alone DNP. No added courtyard collisions.")
