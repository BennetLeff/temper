"""Verify U547 against the original U132 centered tab exports."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

study = Path(__file__).resolve().parent.parent / "mounts"
sys.path.insert(0, str(study))
from artwork import SUFFIXES, normalized, read_drills

pins = {n: h for job, variant, n, h in
        (row.split("\t") for row in (study / "plots.tsv").read_text().splitlines()[1:])
        if job == "tab" and variant == "trial"}
assert set(pins) == {"tab-" + s for s in SUFFIXES}
before, after = Path("../test/art"), Path("art")
holes = {"H1": (209, 74), "H2": (209, 52), "H3": (264, 63)}


def masks(data):
    selected = active = None
    checked = {}
    for line in data.decode().splitlines():
        if re.fullmatch(r"D\d+\*", line):
            selected = line
        elif line.startswith("%TO.C,"):
            active = line[6:-2]
        elif line == "%TD*%":
            active = None
        elif selected == "D10*" and line != "M02*":
            hit = re.fullmatch(r"X(\d+)000000Y-(\d+)000000D03\*", line)
            assert hit and active in holes and active not in checked, line
            checked[active] = tuple(map(int, hit.groups()))
    assert checked == holes


def verify(name, left, right):
    assert sha256(left).hexdigest() == pins[name]
    if name.endswith((".gbs", ".gts")):
        old, new = b"%ADD10C,2.700000*%", b"%ADD10C,3.300000*%"
        masks(right)
    elif name.endswith("-NPTH.drl"):
        old, new = b"\nT1C2.700\n", b"\nT1C3.300\n"
    else:
        assert left == right, name
        return
    assert left.count(old) == 1 and left.replace(old, new) == right, name


for folder, size in [(before, 2.7), (after, 3.3)]:
    assert {path.name for path in folder.iterdir()} == set(pins)
    assert read_drills(folder / "tab-NPTH.drl") == Counter((*p, size) for p in holes.values())
for name in pins:
    verify(name, normalized(before / name), normalized(after / name))
for name, old, new in [
    ("tab-F_Mask.gts", b"%TO.C,H1", b"%TO.C,H2"),
    ("tab-B_Mask.gbs", b"3.300000", b"3.310000"),
    ("tab-NPTH.drl", b"Y-52.0", b"Y-52.1"),
    ("tab-F_Cu.gtl", b"D03*", b"D02*"),
]:
    data = normalized(after / name)
    assert old in data
    try:
        verify(name, normalized(before / name), data.replace(old, new, 1))
    except AssertionError:
        continue
    raise ValueError(name)
print("U547 matched fourteen tab exports allowing two mask definitions and one NPTH tool change. Four controls failed as expected.")
