"""Render the wiring schedule on an isolated copy. Rust checks both exports."""

import runpy
from pathlib import Path
from uuid import UUID, uuid5

here = Path(__file__).resolve().parent
root = UUID("333dfbd3-34f7-529a-9e72-7310ff2d001b")
sch = Path("section.kicad_sch")
lib = Path("native21.kicad_sym")
if not Path(".series-scratch").is_file() or Path("section.kicad_pcb").exists():
    raise SystemExit("Require a new schematic-only directory")


def uid(tag):
    return str(uuid5(root, "rfq03/series/" + tag))


def insert(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


s = insert(sch.read_text(), "BUS OBSERVER STUDY - OPEN FEEDS", "SERIES BREAKS - NO CONTROLLER")
s = insert(s, "2160 2090", "2160 2380")
s = insert(s, 'global_label "bias_feed"', 'global_label "l_filt"')
rows = []
types = {}
for row in (here / "parts.tsv").read_text().splitlines():
    ref, part, fp, _, pins, *nets = row.split("\t")
    if ref in ("U77", "U78", "U79", "U80"):
        types[ref] = ["passive"] * 4
    if ref in ("Q10", "Q11"):
        types[ref] = ["input", "passive", "passive"]
    rows.append((ref, part, fp, pins.split(","), nets))
append = runpy.run_path(str(here.parent / "j4f/symbols.py"))["append_sheet"]
append(s, lib, sch, rows, str(root), uid, insert, offset=81, pin_types=types)
left = " 180) (effects (font (size 1.016 1.016)) (justify left))"
s = sch.read_text()
if s.count(left) != 53:
    raise ValueError(s.count(left))
s = s.replace(left, left.replace("justify left", "justify right"))
for k in ("K1", "K2"):
    start = s.index(f'(symbol (lib_id "Native21:Part_{k}")')
    end = s.index("(instances ", start)
    s = s[:start] + insert(s[start:end], "(on_board yes)", "(on_board no)") + s[end:]
sch.write_text(s)
table = Path("fp-lib-table")
table.write_text(
    table.read_text().rstrip()[:-1]
    + '  (lib (name "Package_DIP")(type "KiCad")(uri "${KIPRJMOD}/candidate-libs/Package_DIP.pretty")(options "")(descr "Series study"))\n)\n'
)
