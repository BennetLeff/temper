"""Private board-only NPTH variant. All three hole positions stay fixed."""
import re
from pathlib import Path

assert Path("../../.scratch").is_file() and Path.cwd().name == "trial"
source = "NPTH_2.7mm"
target = "NPTH_3.3mm"
folder = Path("libs/Temper_UI_holes.pretty")
board = Path("tab.kicad_pcb")


def resize(block):
    for old, new in [
        (source, target), ("NPTH 2.7 mm", "NPTH 3.3 mm"),
        ("(size 2.7 2.7)", "(size 3.3 3.3)"), ("(drill 2.7)", "(drill 3.3)"),
    ]:
        assert block.count(old) == 1
        block = block.replace(old, new)
    assert block.count("(pad ") == block.count("np_thru_hole circle") == 1
    assert block.count("(end 3 0) (stroke") == 2
    return block


def enlarge(match):
    block = match[0]
    assert "(attr board_only exclude_from_pos_files exclude_from_bom)" in block
    return resize(block)


text = board.read_text()
assert target not in text and text.count(source) == 3
updated, n = re.subn(r'(?ms)^\t\(footprint "Temper_UI_holes:NPTH_2\.7mm"\n.*?^\t\)$', enlarge, text)
assert n == 3 and source not in updated
with (folder / (target + ".kicad_mod")).open("x") as new:
    new.write(resize((folder / (source + ".kicad_mod")).read_text()))
board.write_text(updated)
