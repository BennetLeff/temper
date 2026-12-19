"""Render only the reviewed endpoints. Rust requires equality with the Atopile build."""
import runpy
from pathlib import Path
from uuid import UUID, uuid5

here = Path(__file__).resolve().parent
root = UUID("333dfbd3-34f7-529a-9e72-7310ff2d001b")
sch = Path("section.kicad_sch")
lib = Path("native21.kicad_sym")
if not Path(".pivot-scratch").is_file() or Path("section.kicad_pcb").exists():
    raise SystemExit("Use a new schematic-only study directory")


def uid(tag):
    return str(uuid5(root, "rfq03/discrete/" + tag))


def insert(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


s = insert(sch.read_text(), "21-candidate", "DISCRETE STUDY - OPEN FEEDS - DO NOT BUILD")
s = insert(s, "2160 1400", "2160 1870")
for line in (here / "moves.tsv").read_text().splitlines():
    ref, old, new, x, y = line.split()
    tag = f'global_label "{old}" (shape bidirectional) (at {x} {y} '
    s = insert(s, tag, tag.replace(old, new))
rows = []
for line in (here / "parts.tsv").read_text().splitlines():
    ref, mpn, footprint, _, labels, *nets = line.split()
    rows.append((ref, mpn, footprint, labels.split(","), nets))
append = runpy.run_path(str(here.parent / "j4f/symbols.py"))["append_sheet"]
append(s, lib, sch, rows, str(root), uid, insert)

# The native exporter left-justifies both sides. On a left-facing pin that
# places the label across the pin number and function. Flip justification
# only in this disposable sheet, retaining all electrical attachment points.
left = " 180) (effects (font (size 1.016 1.016)) (justify left))"
s = sch.read_text()
if s.count(left) != 608:
    raise ValueError("unexpected label count")
sch.write_text(s.replace(left, left.replace("justify left", "justify right")))
