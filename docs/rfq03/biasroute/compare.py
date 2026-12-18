"""Prove the nine-stroke delta, unchanged export groups and direction of gains."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
import sys


def skeleton(path):
    # Remove the refreshed polygon caches. Keep all zone definitions, including outlines.
    data, n = re.subn(rb"(?ms)^\t\t\(filled_polygon\n.*?^\t\t\)\n", b"", path.read_bytes())
    assert n == 246
    return data


def check_routes(before, after):
    name = "controller.kicad_pcb"
    src, out = skeleton(before / name), skeleton(after / name)
    assert out == skeleton(after / "patched.pcb")
    segment = re.compile(rb"(?ms)^\t\(segment\n.*?^\t\)\n")
    assert segment.sub(b"", src) == segment.sub(b"", out)
    left, right = segment.findall(src), segment.findall(out)
    assert len(left) == len(right) == 5678
    changed = Counter()
    for a, b in zip(left, right):
        if a == b:
            continue
        endpoints = rb"(?m)^\t\t\((?:start|end) .*?\)\n"
        assert re.sub(endpoints, b"", a) == re.sub(endpoints, b"", b)
        assert b'(net "BIAS_GOOD_RB")' in b and b'(width 0.15)' in b
        changed[re.search(rb'\(layer "(.+?)"\)', b)[1]] += 1
    assert changed == {b"F.Cu": 7, b"B.Cu": 2}


def stripped(path):
    rows = path.read_bytes().splitlines(keepends=True)
    fixed = [s for s in rows if not s.startswith((b"%TF.CreationDate,",
             b"G04 Created by KiCad (PCBNEW 10.0.4) date ",
             b"; DRILL file KiCad 10.0.4 date ", b"; #@! TF.CreationDate,"))]
    assert len(fixed) == len(rows) - 2
    return fixed


def check_art(before, after):
    for ext in ["In1_Cu.g1", "In2_Cu.g2", "In3_Cu.g3", "In4_Cu.g4",
                "F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp", "B_Paste.gbp", "PTH.drl", "NPTH.drl"]:
        rel = "plots/controller-" + ext
        assert stripped(before / rel) == stripped(after / rel), rel
    for rel in ["pos.csv", "pins.net", "controller.kicad_sch", "controller.kicad_dru", "planes.tsv"]:
        assert (before / rel).read_bytes() == (after / rel).read_bytes(), rel


def rows(folder, name):
    return [row.split("\t") for row in (folder / name).read_text().splitlines()]


def check_gain(before, after):
    old, new = (rows(phase, "feedback.tsv") for phase in (before, after))
    assert len(old) == len(new) == 8
    reduced = {}
    for a, b in zip(old, new):
        assert a[:5] == b[:5]
        if a != b:
            assert a[1] == "BIAS_GOOD_RB"
            reduced[a[2]] = tuple(int(a[i]) - int(b[i]) for i in (5, 7, 9))
            assert all(Decimal(a[i]) > Decimal(b[i]) for i in (6, 8, 10))
    assert reduced == {"F.Cu": (1, 1, 1), "B.Cu": (0, 1, 1)}
    old, new = (rows(phase, "bounds.tsv") for phase in (before, after))
    assert len(old) == 10 and len(new) == 9
    assert [row[:3] for row in old if row[-1] == "0"] == [["F.Cu", "221296938", "58025000"]]
    assert all(row[-1] == "1" for row in new)


if __name__ == "__main__":
    before, after = Path("before"), Path("after")
    if sys.argv[1:] == ["swap"]:
        check_gain(after, before)
    else:
        assert len(sys.argv) == 1
        check_routes(before, after)
        check_art(before, after)
        check_gain(before, after)
