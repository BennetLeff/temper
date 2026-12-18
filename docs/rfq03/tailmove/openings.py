"""Compare every rear SMD paste and mask aperture to every T1 via drill."""
from decimal import Decimal
from math import hypot
from pathlib import Path
import re


def nm(mm):
    value = Decimal(mm) * 1000000
    assert value == int(value)
    return int(value)


def apertures(file):
    shapes = {}
    flashes = {}
    aperture = None
    for row in file.read_text().splitlines():
        if match := re.fullmatch(r"%ADD(\d+)RoundRect,([^*]+)\*%", row):
            r, *coords, angle = map(nm, match[2].split("X"))
            x, y = abs(coords[0]), abs(coords[1])
            assert not angle and len(coords) == 8
            assert set(zip(coords[::2], coords[1::2])) == {(a, b) for a in (-x, x) for b in (-y, y)}
            shapes[match[1]] = x, y, r
        elif match := re.fullmatch(r"D(\d+)\*", row):
            aperture = shapes.get(match[1])
        elif match := re.fullmatch(r"X(\d+)Y-(\d+)D03\*", row):
            p = int(match[1]), int(match[2])
            assert p not in flashes
            flashes[p] = aperture
    return flashes


def measure(phase):
    plots = Path(phase) / "plots"
    mask = apertures(plots / "controller-B_Mask.gbs")
    paste = apertures(plots / "controller-B_Paste.gbp")
    assert len(paste) == 16 and paste.items() <= mask.items()
    drill = (plots / "controller-PTH.drl").read_text().splitlines()
    assert "T1C0.300" in drill and "METRIC" in drill and "G90" in drill
    vias = []
    for row in drill[drill.index("T1")+1:drill.index("T2")]:
        m = re.fullmatch(r"X([\d.]+)Y-([\d.]+)", row)
        assert m
        vias.append((nm(m[1]), nm(m[2])))
    assert len(set(vias)) == len(vias) == 1334
    distances = {}
    for line in (Path(phase) / "lands.tsv").read_text().splitlines()[1:]:
        name, *values = line.split("\t")
        if name.startswith("J3."):
            continue
        x, y, width, height, radius = map(nm, values)
        dx, dy, r = paste.pop((x, y))
        assert (2*(dx+r), 2*(dy+r), r) == (width, height, radius)
        # Rounded rectangle = core rectangle dilated by r.
        distances[name] = min(hypot(max(abs(x-u)-dx, 0), max(abs(y-v)-dy, 0))
                              - r - 150000 for u, v in vias)
    assert not paste and len(distances) == 16
    return distances


old, new = measure("before"), measure("after")
assert old.keys() == new.keys()
print("land\tbefore_mm\tafter_mm")
for name in sorted(old):
    assert new[name] >= old[name] > 0
    print(f"{name}\t{old[name]/1e6:.6f}\t{new[name]/1e6:.6f}")
