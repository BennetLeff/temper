"""Run only in a private project. Modify reported track ends in memory, then refill."""

import json
import math
import sys
from pathlib import Path

import pcbnew as k

report, stem = sys.argv[1:]
assert Path("../.scratch").is_file() and k.GetBuildVersion() == "10.0.4"
project = Path(stem + ".kicad_pro").resolve()
assert k.GetSettingsManager().LoadProject(str(project), True)
board = k.LoadBoard(str(project.with_suffix(".kicad_pcb")))
warnings = next(
    r for r in json.loads(Path(report).read_text()) if r["source"] == stem + ".kicad_pcb"
)["violations"]


def point(p):
    return (p.x, p.y)


def by_uuid(items):
    return {item.m_Uuid.AsString(): item for item in items}


def identity(b):
    tracks = {}
    vias = {}
    for uid, item in by_uuid(b.GetTracks()).items():
        if isinstance(item, k.PCB_VIA):
            vias[uid] = (
                point(item.GetPosition()),
                item.GetNetname(),
                item.GetWidth(item.TopLayer()),
                item.GetDrillValue(),
                item.TopLayer(),
                item.BottomLayer(),
            )
        else:
            tracks[uid] = (
                point(item.GetStart()),
                point(item.GetEnd()),
                item.GetNetname(),
                item.GetWidth(),
                item.GetLayer(),
            )
    return (
        tracks,
        vias,
        {
            uid: (point(p.GetPosition()), p.GetNetname(), p.GetNumber())
            for uid, p in by_uuid(b.GetPads()).items()
        },
    )


def connected(b):
    assert b.BuildConnectivity()
    graph = b.GetConnectivity()
    graph.RecalculateRatsnest()
    assert graph.GetUnconnectedCount(False) == 0


connected(board)
tracks, vias, pads = identity(board)
items = by_uuid(board.GetTracks())
features = by_uuid(board.GetFootprints())
moves = {}
affected = {}
holes = []
for w in warnings:
    if w["type"] == "missing_courtyard":
        fp = features[w["items"][0]["uuid"]]
        hp = list(fp.Pads())
        assert len(hp) == 1 and hp[0].GetAttribute() == k.PAD_ATTRIB_NPTH
        assert fp.IsExcludedFromBOM() and not hp[0].GetNetname()
        holes.append([fp.GetReference(), hp[0].GetDrillSize().x])
        continue
    assert w["type"] == "track_not_centered_on_via"
    tr, via = [x["uuid"] for x in w["items"]]
    a, b, net, width, layer = tracks[tr]
    c, vnet, dia, drill, *_ = vias[via]
    assert items[via].GetWidth(layer) == dia
    assert net and net == vnet and tr not in affected
    assert (w["items"][1]["pos"]["x"], w["items"][1]["pos"]["y"]) == tuple(n / 1e6 for n in c)
    offset = min(math.dist(a, c), math.dist(b, c))
    assert 0 < offset <= dia / 2 and math.dist(a, c) != math.dist(b, c)
    p = min((a, b), key=lambda p: math.dist(p, c))
    assert moves.setdefault((p, layer, net), via) == via
    affected[tr] = [
        via,
        net,
        items[tr].GetLayerName(),
        round(offset / 1e6, 6),
        [v / 1e6 for v in c],
        width,
        dia,
        drill,
    ]
deleted = []
for tr, (a, b, net, width, layer) in list(tracks.items()):

    def dest(p, layer=layer, net=net):
        via = moves.get((p, layer, net))
        return vias[via][0] if via else p

    start, end = dest(a), dest(b)
    assert ((start, end) != (a, b)) == (tr in affected), tr
    if tr not in affected:
        continue
    obj = items[tr]
    if start == end:
        assert a != start and b != end
        board.Remove(obj)
        deleted.append(tr)
        del tracks[tr]
    else:
        obj.SetStart(k.VECTOR2I(*start))
        obj.SetEnd(k.VECTOR2I(*end))
        tracks[tr] = (start, end, net, width, layer)
print(
    stem,
    "changed",
    len(affected),
    "removed",
    len(deleted),
    "vertices",
    len(moves),
    "holes",
    len(holes),
    flush=True,
)
assert identity(board) == (tracks, vias, pads)
for zone in board.Zones():
    if not zone.GetIsRuleArea():
        zone.UnFill()
filler = k.ZONE_FILLER(board)
assert filler.Fill(board.Zones())
connected(board)
out = Path("test", stem + ".kicad_pcb").resolve()
assert k.SaveBoard(str(out), board)
reloaded = k.LoadBoard(str(out))
connected(reloaded)
assert identity(reloaded) == (tracks, vias, pads)
record = {
    "holes": sorted(holes),
    "affected": affected,
    "deleted": sorted(deleted),
    "vertices": len(moves),
    "vias": len(vias),
    "pads": len(pads),
}
Path("trial.json").write_text(json.dumps(record, sort_keys=True, indent=1) + "\n")
