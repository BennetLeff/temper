"""Track via centers sharing the same saved In2 fill after geometric erosion."""

from itertools import combinations
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"


def compare(b):
    (zone,) = [z for z in b.Zones() if z.IsOnLayer(k.In2_Cu) and not z.GetIsRuleArea()]
    assert zone.GetNetname() == "v3v3" and zone.GetMinThickness() == 250000
    base = k.SHAPE_POLY_SET(zone.GetFilledPolysList(k.In2_Cu))
    base.Unfracture()
    points = [
        o.GetPosition()
        for o in b.GetTracks()
        if o.GetNetname() == "v3v3" and isinstance(o, k.PCB_VIA) and o.IsOnLayer(k.In2_Cu)
    ]
    assert len(points) == 182
    for radius in (0, 50, 100, 120, 125, 150, 175, 200, 250, 300, 350, 400, 450, 500):
        fill = k.SHAPE_POLY_SET(base)
        if radius:
            fill.Deflate(radius * 1000, k.CORNER_STRATEGY_ROUND_ALL_CORNERS, 1000)
        groups = []
        for i in range(fill.OutlineCount()):
            group = sorted((p.x, p.y) for p in points if fill.Contains(p, i))
            if group:
                groups.append(group)
        members = {p for group in groups for p in group}
        pairs = {pair for group in groups for pair in combinations(group, 2)}
        if radius == 0:
            assert {(p.x, p.y) for p in points} - members == {(93600000, 48600000)}
            assert len(pairs) == 7069
        yield radius, fill.OutlineCount(), len(groups), members, pairs


reference = {}
print(
    "trial\terosion_um\tpolygons\tpolygons_with_vias\tvia_centers\tshared_pairs\tcenters_lost\tcenters_gained\tpairs_lost\tpairs_gained"
)
for case in ("reference", "minimal", "routes"):
    board = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    for radius, count, used, sites, pairs in compare(board):
        if case == "reference":
            reference[radius] = sites, pairs
        old, links = reference[radius]
        assert not (old - sites) and not (links - pairs)
        print(
            case,
            radius,
            count,
            used,
            len(sites),
            len(pairs),
            len(old - sites),
            len(sites - old),
            len(links - pairs),
            len(pairs - links),
            sep="\t",
            flush=True,
        )
