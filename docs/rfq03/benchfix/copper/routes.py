"""Shortest in-copper distance from the RECOM output pins to each rail capacitor. argv: board
(KiCad python). The copper of one net (pads, tracks, zone fills, all four layers, joined at vias
and through-hole pads) is rasterised at 0.1 mm and searched with 16 directions; the result is
pad edge to pad edge, in-plane, and reads at most about 3 % long."""

import heapq
import math
import sys

import pcbnew as p

STEP = 0.1
LAYERS = [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]
# module, nets, VOUT- pins, window (x0, y0, x1, y1), capacitors on the rail near the channel
CASES = [
    ("U41", "p_ha", "n_ha", (38.0, 15.0, 95.0, 126.0), ["C75", "C104", "C80", "C135", "C10"]),
    ("U42", "p_hb", "n_hb", (0.0, 15.0, 48.0, 126.0), ["C82", "C108", "C87", "C139", "C17"]),
]
PLUS = ["28", "29"]
MINUS = [str(n) for n in [19, 20, 21, 22, 23, 24, 25, 26, 27, 30, 31, 35, 36]]
board = p.LoadBoard(sys.argv[1])
MM = p.FromMM


def cells_of(poly, x0, y0, nx, ny):
    bb = poly.BBox()
    lo_i, hi_i = max(0, int((p.ToMM(bb.GetLeft()) - x0) / STEP)), min(nx - 1, int((p.ToMM(bb.GetRight()) - x0) / STEP) + 1)
    lo_j, hi_j = max(0, int((p.ToMM(bb.GetTop()) - y0) / STEP)), min(ny - 1, int((p.ToMM(bb.GetBottom()) - y0) / STEP) + 1)
    for i in range(lo_i, hi_i + 1):
        x = MM(x0 + i * STEP)
        for j in range(lo_j, hi_j + 1):
            if poly.Collide(p.VECTOR2I(x, MM(y0 + j * STEP))):
                yield i, j


def shape(item, layer):
    s = p.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(s, layer, 0, 1000, p.ERROR_INSIDE)
    return s


def copper(net, window):
    x0, y0, x1, y1 = window
    nx, ny = int((x1 - x0) / STEP) + 1, int((y1 - y0) / STEP) + 1
    cells = [set() for _ in LAYERS]
    links = []  # (i, j): all layers joined here
    pads = {}
    for k, layer in enumerate(LAYERS):
        for t in board.GetTracks():
            if t.GetNetname() == net and t.Type() != p.PCB_VIA_T and t.GetLayer() == layer:
                cells[k].update(cells_of(shape(t, layer), x0, y0, nx, ny))
        for z in board.Zones():
            if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(layer):
                cells[k].update(cells_of(z.GetFilledPolysList(layer), x0, y0, nx, ny))
        for f in board.GetFootprints():
            for pad in f.Pads():
                if pad.GetNetname() == net and pad.IsOnLayer(layer):
                    c = set(cells_of(shape(pad, layer), x0, y0, nx, ny))
                    cells[k].update(c)
                    pads.setdefault((f.GetReference(), pad.GetNumber()), set()).update((k, i, j) for i, j in c)
    holes = [t for t in board.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname() == net]
    holes += [q for f in board.GetFootprints() for q in f.Pads() if q.GetNetname() == net and q.HasHole()]
    for h in holes:
        q = h.GetPosition()
        r = p.ToMM(h.GetDrillValue() if h.Type() == p.PCB_VIA_T else max(h.GetDrillSize().x, h.GetDrillSize().y)) / 2 + 0.1
        ci, cj, n = (p.ToMM(q.x) - x0) / STEP, (p.ToMM(q.y) - y0) / STEP, int(r / STEP) + 1
        ring = [
            (i, j)
            for i in range(int(ci) - n, int(ci) + n + 2)
            for j in range(int(cj) - n, int(cj) + n + 2)
            if math.hypot(i - ci, j - cj) * STEP <= r
        ]
        links.append(ring)
    return cells, links, pads


MOVES = [(1, 0), (0, 1), (1, 1), (1, -1), (2, 1), (1, 2), (2, -1), (1, -2)]
MOVES += [(-a, -b) for a, b in MOVES]


def search(cells, links, start):
    join = {}
    for n, ring in enumerate(links):
        for c in ring:
            join.setdefault(c, []).append(n)
    dist = {c: 0.0 for c in start}
    heap = [(0.0, c) for c in start]
    heapq.heapify(heap)

    def push(c, d):
        if d < dist.get(c, 1e9):
            dist[c] = d
            heapq.heappush(heap, (d, c))

    while heap:
        d, (k, i, j) = heapq.heappop(heap)
        if d > dist[k, i, j]:
            continue
        for a, b in MOVES:
            if (i + a, j + b) not in cells[k]:
                continue
            if abs(a) == 2 and not ((i + a // 2, j) in cells[k] and (i + a // 2, j + b) in cells[k]):
                continue
            if abs(b) == 2 and not ((i, j + b // 2) in cells[k] and (i + a, j + b // 2) in cells[k]):
                continue
            push((k, i + a, j + b), d + STEP * math.hypot(a, b))
        for n in join.get((i, j), []):
            for other in range(len(LAYERS)):
                for c in links[n]:
                    if c in cells[other]:
                        push((other, *c), d + STEP * math.hypot(c[0] - i, c[1] - j))
    return dist


for module, plus, minus, window, caps in CASES:
    result = {}
    for net, pins, number in ((plus, PLUS, "1"), (minus, MINUS, "2")):
        cells, links, pads = copper(net, window)
        start = set().union(*(pads[module, n] for n in pins))
        dist = search(cells, links, start)
        for cap in caps:
            reach = [dist[c] for c in pads.get((cap, number), ()) if c in dist]
            result.setdefault(cap, []).append("%.1f" % min(reach) if reach else "-")
    out = [q.GetPosition() for q in board.FindFootprintByReference(module).Pads() if q.GetNumber() in PLUS]
    for cap in caps:
        f = board.FindFootprintByReference(cap)
        (c,) = [q.GetPosition() for q in f.Pads() if q.GetNumber() == "1"]
        straight = min(math.hypot(p.ToMM(q.x - c.x), p.ToMM(q.y - c.y)) for q in out)
        part = f.GetFieldText("MPN") if f.HasField("MPN") else f.GetValue()
        print(module, cap, part, "straight", "%.2f" % straight, "plus", result[cap][0], "minus", result[cap][1], sep="\t")

# Regulator input/output decoupling: the two nearest capacitors by copper from the named pins.
REGULATORS = [("U38", "p_ha", ["1"]), ("U39", "p_hb", ["1"]), ("U26", "v24_raw", ["15", "16"]), ("U26", "v15_ls", ["1", "3", "20"])]
for ref, net, pins in REGULATORS:
    at = board.FindFootprintByReference(ref).GetPosition()
    x, y = p.ToMM(at.x), p.ToMM(at.y)
    cells, links, pads = copper(net, (x - 30, y - 30, x + 30, y + 30))
    dist = search(cells, links, set().union(*(pads[ref, n] for n in pins)))
    near = []
    for (cap, _), c in pads.items():
        reach = [dist[k] for k in c if k in dist]
        returns = {q.GetNetname() for q in board.FindFootprintByReference(cap).Pads()} - {net}
        if cap.startswith("C") and reach and returns <= {"n_ha", "n_hb", "n_ls"}:
            near.append((round(min(reach), 1), cap))
    print(ref, net, "nearest", *[f"{c} {d}" for d, c in sorted(near)[:2]], sep="\t")
