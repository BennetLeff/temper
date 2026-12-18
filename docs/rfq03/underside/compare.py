"""Check that zone changes in the control pairs stay confined to J3."""

from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"


def read(case):
    b = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    groups = {}
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        for ly in z.GetLayerSet().Seq():
            if ly not in b.GetEnabledLayers().CuStack():
                continue
            key = (b.GetLayerName(ly), z.GetNetname())
            p = k.SHAPE_POLY_SET(z.GetFilledPolysList(ly))
            p.Unfracture()
            if key in groups:
                groups[key].BooleanAdd(p)
            else:
                groups[key] = p
    return groups


def window(left, top, right, bottom):
    w = k.SHAPE_POLY_SET()
    w.NewOutline()
    for x, y in ((left, top), (right, top), (right, bottom), (left, bottom)):
        w.Append(round(x * 1e6), round(y * 1e6))
    return w


boards = {name: read(name) for name in ("original", "pour", "moved", "final")}
region = window(202, 20, 219, 28)
local = window(204.34, 21.39, 215.66, 25.30)
rows = ["before\tafter\tlayer\tnet\tchanged_mm2\toutside_mm2"]
for a, b in (
    ("original", "pour"),
    ("moved", "final"),
    ("original", "moved"),
    ("original", "final"),
):
    isolate = b == "pour" or a == "moved"
    assert boards[a].keys() == boards[b].keys()
    changes = set()
    for key, source in sorted(boards[a].items()):
        p = k.SHAPE_POLY_SET(source)
        p.BooleanXor(boards[b][key])
        total = abs(p.Area()) / 1e12
        if total <= 1e-6:
            continue
        changes.add(key)
        p.BooleanSubtract(local if isolate else region)
        outside = abs(p.Area()) / 1e12
        rows.append(f"{a}\t{b}\t{key[0]}\t{key[1]}\t{total:.9f}\t{outside:.9f}")
        if not isolate and key == ("B.Cu", "selv_gnd"):
            # The placement-only control reproduces this remote sliver, including its bounds.
            assert p.OutlineCount() == 1 and 0 < outside < 0.00018
            p.BooleanSubtract(window(182.068, 21.510, 182.120, 21.562))
            assert not p.OutlineCount()
        else:
            assert outside <= 1e-6, rows[-1]
    expected = set()
    if b != "moved":
        expected.add(("In4.Cu", "selv_gnd"))
    if not isolate:
        expected.add(("B.Cu", "selv_gnd"))
    assert changes == expected, changes
Path("changes.tsv").write_text("\n".join(rows) + "\n")
