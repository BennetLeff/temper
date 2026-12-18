"""Report layer-level symmetric differences after reloading all filled zones."""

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


after = read("final")
local = window(197, 20, 220, 28)
print("reference\tlayer\tnet\txor_mm2\toutside_local_mm2")
for ref, folder in (("U92", "original"), ("U96", "base")):
    before = read(folder)
    assert after.keys() == before.keys()
    for layer, net in sorted(before):
        p = k.SHAPE_POLY_SET(before[layer, net])
        p.BooleanXor(after[layer, net])
        total = abs(p.Area()) / 1e12
        if not total:
            continue
        p.BooleanSubtract(local)
        outside = abs(p.Area()) / 1e12
        if layer in {"In1.Cu", "In4.Cu"}:
            assert outside == 0
        print(f"{ref}\t{layer}\t{net}\t{total:.12f}\t{outside:.12f}")
