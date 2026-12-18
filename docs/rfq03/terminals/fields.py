"""Measure ground-via proximity and quantify all filled zone changes against U100."""

from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"


def read(board):
    groups = {}
    for zone in sorted(board.Zones(), key=lambda z: z.GetZoneName()):
        if zone.GetIsRuleArea():
            continue
        for layer in zone.GetLayerSet().Seq():
            if layer not in board.GetEnabledLayers().CuStack():
                continue
            key = board.GetLayerName(layer), zone.GetNetname()
            p = k.SHAPE_POLY_SET(zone.GetFilledPolysList(layer))
            p.Unfracture()
            groups.setdefault(key, k.SHAPE_POLY_SET()).BooleanAdd(p)
    return groups


def transitions(b, fill):
    plane = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
    pads = list(b.FindFootprintByReference("J3").Pads())
    nets = {o.GetNetname() for o in pads}
    vias = [o for o in b.GetTracks() if isinstance(o, k.PCB_VIA)]
    stitches = [
        o.GetPosition()
        for o in vias
        if o.GetNetname() == "selv_gnd"
        and o.TopLayer() == k.F_Cu
        and o.BottomLayer() == k.B_Cu
        and plane.Contains(o.GetPosition())
    ]
    terminals = pads + [v for v in vias if v.GetNetname() in nets]
    assert len(terminals) == 19
    rows = []
    for o in terminals:
        p = o.GetPosition()
        assert not plane.Contains(p)
        d, x, y = min(((v - p).EuclideanNorm(), v.x, v.y) for v in stitches)
        kind = "via" if isinstance(o, k.PCB_VIA) else "J3." + o.GetNumber()
        rows.append(
            f"{o.GetNetname()}\t{kind}\t{p.x / 1e6:.6f}\t{p.y / 1e6:.6f}\t{x / 1e6:.6f}\t{y / 1e6:.6f}\t{d / 1e6:.6f}"
        )
    return sorted(rows)


print("trial\tlayer\tnet\tchanged_fill_mm2\tnet_gain_mm2")
for case in ("reference", "minimal", "routes"):
    board = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    after = read(board)
    near = transitions(board, after["In1.Cu", "selv_gnd"])
    if case == "reference":
        before = after
        expected = near
        Path("transitions.tsv").write_text(
            "net\tterminal\tx_mm\ty_mm\tground_x_mm\tground_y_mm\tcenter_distance_mm\n"
            + "\n".join(near)
            + "\n"
        )
        continue
    assert expected == near
    assert before.keys() == after.keys()
    for key in sorted(before):
        p = k.SHAPE_POLY_SET(before[key])
        p.BooleanXor(after[key])
        if not p.Area():
            continue
        assert key[0] in {"F.Cu", "In1.Cu", "In2.Cu"}
        gain = (after[key].Area() - before[key].Area()) / 1e12
        print(case, *key, f"{abs(p.Area()) / 1e12:.6f}", f"{gain:.6f}", sep="\t")
