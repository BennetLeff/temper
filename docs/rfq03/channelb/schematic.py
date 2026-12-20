"""KiCad I/O for an isolated copy of the pivot. verify.rs checks the export."""

import runpy
from pathlib import Path
from uuid import UUID, uuid5

here = Path(__file__).resolve().parent
root = UUID("333dfbd3-34f7-529a-9e72-7310ff2d001b")
sch = Path("section.kicad_sch")
lib = Path("native21.kicad_sym")
if not Path(".channel-scratch").is_file() or Path("section.kicad_pcb").exists():
    raise SystemExit("Use an empty study directory")


def uid(tag):
    return str(uuid5(root, "rfq03/bus-observer/" + tag))


def insert(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


s = insert(sch.read_text(), "DISCRETE STUDY", "BUS OBSERVER STUDY")
s = insert(s, "2026-10-07", "2026-12-19")
s = insert(s, "2160 1870", "2160 2090")
rows = []
for line in (here / "parts.tsv").read_text().splitlines():
    ref, mpn, fp, _, labels, *nets = line.split()
    rows.append((ref, mpn, fp, labels.split(","), nets))

# F2 transfers the supply in the intact state. Its output is downstream of PS1.
types = {
    "F2": ["power_in", "power_out"],
    "U70": ["power_in", "power_in", "power_out"],
    "U71": [
        # Isolated DC/DC secondary output and its return (as on PS1).
        "power_out",
        "power_out",
        "power_in",
        "passive",
        "power_out",
        "input",
        "power_in",
        "power_in",
        "power_in",
        "output",
        "output",
        "power_in",
        "power_out",
        "open_collector",
        "power_in",
        "power_in",
    ],
}
append = runpy.run_path(str(here.parent / "j4f/symbols.py"))["append_sheet"]
append(s, lib, sch, rows, str(root), uid, insert, offset=54, pin_types=types)
left = " 180) (effects (font (size 1.016 1.016)) (justify left))"
s = sch.read_text()
if s.count(left) != 36:
    raise ValueError("unexpected label count")
sch.write_text(s.replace(left, left.replace("justify left", "justify right")))

table = Path("fp-lib-table")
table.write_text(
    table.read_text().rstrip()[:-1]
    + '  (lib (name "Converter_DCDC")(type "KiCad")'
    + '(uri "${KIPRJMOD}/candidate-libs/Converter_DCDC.pretty")(options "")'
    + '(descr "Channel B study only"))\n)\n'
)
