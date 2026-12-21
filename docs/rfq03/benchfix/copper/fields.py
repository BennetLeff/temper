"""Carry the benchparts part numbers (MIC5233, 16SVPK220M, Yageo snubbers, AC2010 resistors) and
the CRCW-HP gate resistors (R10/R12/R18/R20) into the PCB, schematic and project symbol library. argv: old-new.tsv compiled-new.tsv
Only Value and MPN text changes; footprints, pads and nets are untouched. Run with KiCad's Python."""

import sys
from pathlib import Path

import pcbnew as p


def table(path):
    return {r.split("\t")[0]: r.split("\t")[1:] for r in Path(path).read_text().splitlines()}


old, new = table(sys.argv[1]), table(sys.argv[2])
assert old.keys() == new.keys()
change = {r: (old[r][0], new[r][0]) for r in old if old[r] != new[r]}
assert all(old[r][1:] == new[r][1:] for r in change), "only MPN may differ"
# 15 benchparts substitutions, plus the four gate resistors.
assert len(change) == 19, sorted(change)
assert {r for r, (_, c) in change.items() if c == "CRCW12063R90FKEAHP"} == {"R10", "R12", "R18", "R20"}

path = Path("section.kicad_pcb").absolute()
assert Path(".review").is_file()
assert p.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
b = p.LoadBoard(str(path))
for ref, (a, c) in change.items():
    f = b.FindFootprintByReference(ref)
    assert f.GetValue() == a, ref
    f.SetValue(c)
    # R175, R182 and R187 carry the part number in Value only.
    if f.HasField("MPN"):
        assert f.GetFieldText("MPN") == a, ref
        f.SetField("MPN", c)
assert p.SaveBoard(str(path), b)


def swap(file, marker, ref, count):
    a, c = change[ref]
    text = Path(file).read_text()
    start = text.find(marker % ref)
    hits = 0
    while start >= 0:
        key = '(property "Value" "'
        i = text.index(key, start) + len(key)
        assert text[i:].startswith(a + '"'), (file, ref)
        text = text[:i] + c + text[i + len(a) :]
        hits += 1
        start = text.find(marker % ref, i)
    assert hits == count, (file, ref, hits)
    Path(file).write_text(text)


for ref in change:
    swap("section.kicad_sch", '(symbol "Native21:Part_%s"', ref, 1)
    swap("section.kicad_sch", '(symbol (lib_id "Native21:Part_%s")', ref, 1)
    swap("native21.kicad_sym", '(symbol "Part_%s"', ref, 1)
print("updated", len(change), "part numbers in PCB, schematic and symbol library")
