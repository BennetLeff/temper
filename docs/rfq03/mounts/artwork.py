"""Compare complete board exports, allowing only KiCad creation times to change."""

import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

SUFFIXES = {
    "F_Cu.gtl",
    "B_Cu.gbl",
    "In1_Cu.g1",
    "In2_Cu.g2",
    "F_Mask.gts",
    "B_Mask.gbs",
    "F_Paste.gtp",
    "B_Paste.gbp",
    "F_Silkscreen.gto",
    "B_Silkscreen.gbo",
    "Edge_Cuts.gm1",
    "PTH.drl",
    "NPTH.drl",
    "job.gbrjob",
}
TIME = rb"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[+-]\d\d:\d\d|Z)?"


def normalized(path):
    data = path.read_bytes()
    if path.suffix == ".gbrjob":
        prefixes = [b'    "CreationDate": "']
    elif path.suffix == ".drl":
        prefixes = [b"; DRILL file KiCad 10.0.4 date ", b"; #@! TF.CreationDate,"]
    else:
        prefixes = [b"%TF.CreationDate,", b"G04 Created by KiCad (PCBNEW 10.0.4) date "]
    for prefix in prefixes:
        data, n = re.subn(b"(?m)^" + re.escape(prefix) + TIME, prefix + b"<time>", data)
        assert n == 1, (path, prefix)
    return data


def read_drills(path):
    lines = path.read_text().splitlines()
    assert "; #@! TF.FileFunction,NonPlated,1,4,NPTH" in lines and "METRIC" in lines
    assert lines[-1] == "M30" and lines.count("%") == 1
    split = lines.index("%")
    tools = {}
    for line in lines[:split]:
        if line.startswith("T"):
            tool, d = line.split("C")
            assert tool not in tools
            tools[tool] = float(d)
    assert lines[split + 1 : split + 3] == ["G90", "G05"]
    hits = []
    selected = None
    for line in lines[split + 3 : -1]:
        if line in tools:
            selected = tools[line]
        else:
            match = re.fullmatch(r"X([\d.]+)Y-([\d.]+)", line)
            assert match and selected is not None
            hits.append((float(match[1]), float(match[2]), selected))
    return Counter(hits)


def verify(job, holes):
    expected = Counter(
        tuple(map(float, row.split("\t")[2:5]))
        for row in Path(holes).read_text().splitlines()
        if row.startswith(job + "\t") and row.endswith("\tF+B")
    )
    assert len(expected) == {"ui": 7, "tab": 3}[job]
    names = {job + "-" + s for s in SUFFIXES}
    for before, after in [(".", "direct"), ("test", "trial")]:
        a, b = Path(before, "art"), Path(after, "art")
        for folder in (a, b):
            assert {p.name for p in folder.iterdir()} == names
            assert read_drills(folder / (job + "-NPTH.drl")) == expected, "drill coordinates"
        for name in sorted(names):
            left, right = normalized(a / name), normalized(b / name)
            assert left == right, f"export mismatch {name}"
            print(job, after, name, hashlib.sha256(left).hexdigest(), sep="\t")


if __name__ == "__main__":
    verify(*sys.argv[1:])
