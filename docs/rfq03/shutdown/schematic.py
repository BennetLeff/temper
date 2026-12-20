"""Apply the five resistor changes to the private KiCad symbol copies."""

from pathlib import Path

if not Path(".shutdown-scratch").is_file() or Path("section.kicad_pcb").exists():
    raise SystemExit("Require an isolated schematic copy")


def replace(text, start, end, old, new):
    a = text.index(start)
    b = text.index(end, a)
    block = text[a:b]
    if block.count(old) != 1:
        raise ValueError((start, old))
    return text[:a] + block.replace(old, new) + text[b:]


sch = Path("section.kicad_sch")
lib = Path("native21.kicad_sym")
s = sch.read_text().replace("FIELD LOCKOUT STUDY", "SHUTDOWN STUDY")
library = lib.read_text()
parts = {}
for line in Path("../Temper-Field-Study/new.tsv").read_text().splitlines():
    ref, part, fp, _ = line.split("\t")
    parts[ref] = part, fp
for row in Path(__file__).with_name("parts.tsv").read_text().splitlines():
    ref, part, fp, _ = row.split("\t")
    old, land = parts[ref]
    library = replace(library, f'(symbol "Part_{ref}"', "\n))", old, part)
    s = replace(s, f'(symbol "Native21:Part_{ref}"', "\n))", old, part)
    instance = f'(symbol (lib_id "Native21:Part_{ref}")'
    s = replace(s, instance, "(instances ", old, part)
    s = replace(s, instance, "(instances ", land, fp)
lib.write_text(library)
sch.write_text(s)
