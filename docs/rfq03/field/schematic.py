"""Render the wiring schedule on an isolated copy. Rust checks both exports."""

import runpy
from pathlib import Path
from uuid import UUID, uuid5

here = Path(__file__).resolve().parent
root = UUID("333dfbd3-34f7-529a-9e72-7310ff2d001b")
sch = Path("section.kicad_sch")
lib = Path("native21.kicad_sym")
if not Path(".field-scratch").is_file() or Path("section.kicad_pcb").exists():
    raise SystemExit("Require a new schematic-only directory")


def uid(tag):
    return str(uuid5(root, "rfq03/field/" + tag))


def insert(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)



# Each frozen part has a private library entry. Keep instance and pin UUIDs.
def revise(text, start, end, changes):
    i = text.index(start)
    j = text.index(end, i)
    block = text[i:j]
    for a, b in changes:
        block = insert(block, a, b)
    return text[:i] + block + text[j:]


s = insert(sch.read_text(), "SERIES BREAKS - NO CONTROLLER", "FIELD LOCKOUT STUDY - NO CONTROLLER")
s = insert(s, "2160 2380", "2160 2620")
for at in ("1572.2600 1402.0800", "492.7600 2087.8800", "1788.1600 2164.0800"):
    old = f'global_label "power_ok" (shape bidirectional) (at {at} '
    s = insert(s, old, old.replace("power_ok", "start_ok"))
library = lib.read_text()
prior = {}
for line in Path("../Temper-Series-Study/new.tsv").read_text().splitlines():
    ref, part, fp, _ = line.split("\t")
    prior[ref] = part, fp
rows = []
for row in (here / "parts.tsv").read_text().splitlines():
    ref, part, fp, _, pins, *nets = row.split("\t")
    if ref not in prior:
        rows.append((ref, part, fp, pins.split(","), nets))
        continue
    old, footprint = prior[ref]
    values = [(f'"Value" "{old}"', f'"Value" "{part}"')]
    edits = values.copy()
    if ref.startswith("D"):
        edits.extend([('name "K"', 'name "1"'), ('name "A"', 'name "2"')])
    library = revise(library, f'(symbol "Part_{ref}"', "\n))", edits)
    s = revise(s, f'(symbol "Native21:Part_{ref}"', "\n))", edits)
    s = revise(s, f'(symbol (lib_id "Native21:Part_{ref}")', "(instances ",
               values + [(f'"Footprint" "{footprint}"', f'"Footprint" "{fp}"')])
lib.write_text(library)
append = runpy.run_path(str(here.parent / "j4f/symbols.py"))["append_sheet"]
types = {"U81": ["passive", "input", "passive"], "U82": ["passive"] * 4}
append(s, lib, sch, rows, str(root), uid, insert, offset=117, pin_types=types)
left = " 180) (effects (font (size 1.016 1.016)) (justify left))"
sch.write_text(sch.read_text().replace(left, left.replace("justify left", "justify right")))
