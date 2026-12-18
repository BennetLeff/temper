"""Insert only footprint graphics into the two private, centered projects and their libraries."""

import re
import sys
import uuid
from pathlib import Path

# layout/world.py UI_HOLES and TAB_HOLES use tools/floorplan.py dimensions.
RADII = {"7": "4.5", "3.4": "3.5", "2.7": "3"}
HOLE = re.compile(r'(?ms)^\t\(footprint "Temper_UI_holes:NPTH_(7|3\.4|2\.7)mm"\n.*?^\t\)$')


def circles(body, key, dia, indent):
    anchor = indent + '(pad "" np_thru_hole circle\n'
    assert body.count(anchor) == 1 and "CrtYd" not in body
    assert f"(drill {dia})" in body
    shapes = []
    for face in ("F", "B"):
        uid = uuid.uuid5(uuid.NAMESPACE_URL, f"temper/rfq03/mounts/{key}/{face}")
        shapes.append(
            f"{indent}(fp_circle (center 0 0) (end {RADII[dia]} 0) "
            f"(stroke (width 0.05) (type default)) (fill no) "
            f'(layer "{face}.CrtYd") (uuid "{uid}"))\n'
        )
    return body.replace(anchor, "".join(shapes) + anchor)


def add(job):
    assert Path("../../.scratch").is_file() and Path.cwd().name in {"trial", "direct"}
    board = Path(job + ".kicad_pcb")
    keys = set()

    def edit(match):
        body = match.group(0)
        key = re.search(r'\(uuid "([^"]+)"\)', body)[1]
        assert key not in keys
        keys.add(key)
        return circles(body, key, match[1], "\t\t")

    changed, count = HOLE.subn(edit, board.read_text())
    assert count == {"ui": 7, "tab": 3}[job]
    for dia in RADII:
        path = Path(f"libs/Temper_UI_holes.pretty/NPTH_{dia}mm.kicad_mod")
        path.write_text(circles(path.read_text(), path.name, dia, "\t"))
    board.write_text(changed)


if __name__ == "__main__":
    add(sys.argv[1])
