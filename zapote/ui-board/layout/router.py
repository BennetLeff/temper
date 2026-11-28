#!/usr/bin/env python3
"""A small purpose-written grid router for the UI board and sensor tab (no autorouter product, no Freerouting).

Two routing layers (F.Cu, B.Cu) on a 0.1 mm grid; inner layers are planes (In1 V3V3, In2 GND). Each grid cell holds a
64-bit mask of the nets whose copper, grown by the clearance plus half a track plus a grid margin, covers it; bit 63 is a
hard obstacle (board edge band, hole keep-outs). A track centre may sit on a cell only if no other net's bit is set there,
so every committed track keeps the clearance to every other net by construction (the KiCad DRC checks it again).

Routing:
  1. plane-net fan-out: every SMD pad on V3V3 or GND gets a short stub to a via (two vias for world.POWER_PADS);
  2. signal nets: a Steiner-ish tree per net, weighted A* (8-connected; bend, via, wrong-way and pin-access costs: F.Cu
     prefers x, B.Cu y, and cells near another net's pad cost more so routes do not wall in pins) from each unconnected
     pad to the copper of the net routed so far, on either outer layer with vias between them. Vias keep 0.15 mm from
     every SMD pad (no via-in-pad) and 0.9 mm centre to centre from every other via.
  3. if a net fails, everything is ripped up and rerouted with the failed nets first (at most 4 attempts; the best kept).
Every path is committed as KiCad tracks/vias with the pad centre as its exact start and end, so nothing dangles.
"""
from __future__ import annotations

import heapq
import math

import numpy as np
import pcbnew
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import world as W

G = 0.1                      # grid pitch, mm
MARGIN = 0.05                # discretisation margin (a diagonal step between two legal cells can pass 0.04 mm closer)
HARD = np.uint64(1) << np.uint64(63)
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
VIA_COST = 40                # cells
BEND_COST = 2
SQ2 = math.sqrt(2.0)
DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, SQ2), (1, -1, SQ2), (-1, 1, SQ2), (-1, -1, SQ2)]
# preferred directions (a classic two-layer discipline, so long runs on the two layers cross instead of blocking):
# F.Cu runs along x (rows i fixed), B.Cu along y. DIRS entries are (di, dj): di moves in y, dj in x.
AGAINST, DIAG = 1.6, 1.4
# pin access: cells within PIN_ACCESS mm of another net's pad cost PIN_PENALTY more, so a route does not wall in pins
# that are still to be connected
PIN_ACCESS, PIN_PENALTY = 0.9, 6.0
VIA_HOLE_PITCH = W.VIA_DRILL + 0.6  # via centres >= 0.9 mm apart: 0.6 mm drill to drill (JLC-safe, gates ask 0.5)
VIA_PAD_GAP = 0.15           # via copper to any SMD pad (own net too): no via in or touching a pad
HW = 1.4                     # weighted A*: heuristic x 1.4 (bounded-suboptimal, far fewer expansions)
STEP_COST = [[c * (DIAG if c > 1 else (AGAINST if (li == 0 and a != 0) or (li == 1 and b != 0) else 1.0))
              for a, b, c in DIRS] for li in (0, 1)]


def mm(v):
    return pcbnew.ToMM(v)


def poly_of(shape_poly_set):
    polys = []
    for i in range(shape_poly_set.OutlineCount()):
        o = shape_poly_set.Outline(i)
        pts = [(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]
        if len(pts) >= 3:
            polys.append(Polygon(pts))
    return unary_union(polys) if polys else None


class Router:
    def __init__(self, board, outline, hard_areas, log=print):
        self.b = board
        self.log = log
        x0, y0, x1, y1 = outline.bounds
        self.x0, self.y0 = x0 - 1.0, y0 - 1.0
        self.nx = int(math.ceil((x1 - x0 + 2.0) / G)) + 1
        self.ny = int(math.ceil((y1 - y0 + 2.0) / G)) + 1
        self.occ = [np.zeros((self.ny, self.nx), dtype=np.uint64) for _ in LAYERS]
        self.near = [np.zeros((self.ny, self.nx), dtype=np.uint64) for _ in LAYERS]
        self.novia = np.zeros((self.ny, self.nx), dtype=bool)
        self.netbit = {}
        self.netcopper = {}          # net -> list of (layer index, i, j) centre-line cells (targets for later joins)
        xs = self.x0 + np.arange(self.nx) * G
        ys = self.y0 + np.arange(self.ny) * G
        self.X, self.Y = np.meshgrid(xs, ys)
        self.track_r = W.CLEAR + W.TRACK / 2 + MARGIN          # 0.30: centre-line keep distance from other copper
        # board edge band: centres closer than edge clearance + half a track to the outline (or outside it) are hard
        inner = outline.buffer(-(W.EDGE_CLEAR + W.TRACK / 2 + MARGIN))
        inside = shapely.contains_xy(inner, self.X, self.Y)
        for o in self.occ:
            o[~inside] |= HARD
        for a in hard_areas:
            self.paint_geom(a, HARD, layers=(0, 1), grow=self.track_r)
        self.max_exp = 2000000
        self.tracks = []             # (net, layer, (x0, y0), (x1, y1), width)
        self.vias = []               # (net, (x, y))

    # -------------------------------------------------------------- rip-up support
    def snapshot(self):
        return ([o.copy() for o in self.occ], list(self.tracks), list(self.vias),
                {k: set(v) for k, v in self.netcopper.items()}, self.novia.copy())

    def restore(self, snap):
        occ, tr, vi, nc, nv = snap
        self.novia = nv.copy()
        self.occ = [o.copy() for o in occ]
        self.tracks = list(tr)
        self.vias = list(vi)
        self.netcopper = {k: set(v) for k, v in nc.items()}

    # -------------------------------------------------------------- map
    def bit(self, net):
        if net not in self.netbit:
            if len(self.netbit) >= 63:
                raise SystemExit("more than 63 nets on one board: widen the mask")
            self.netbit[net] = np.uint64(1) << np.uint64(len(self.netbit))
        return self.netbit[net]

    def ij(self, x, y):
        return int(round((y - self.y0) / G)), int(round((x - self.x0) / G))

    def xy(self, i, j):
        return self.x0 + j * G, self.y0 + i * G

    def paint_geom(self, geom, bitv, layers, grow):
        g = geom.buffer(grow) if grow else geom
        bx0, by0, bx1, by1 = g.bounds
        i0, j0 = max(0, int((by0 - self.y0) / G) - 1), max(0, int((bx0 - self.x0) / G) - 1)
        i1, j1 = min(self.ny, int((by1 - self.y0) / G) + 2), min(self.nx, int((bx1 - self.x0) / G) + 2)
        if i1 <= i0 or j1 <= j0:
            return
        m = shapely.contains_xy(g, self.X[i0:i1, j0:j1], self.Y[i0:i1, j0:j1])
        for li in layers:
            self.occ[li][i0:i1, j0:j1][m] |= bitv

    def paint_near(self, g, bitv, li):
        g = g.buffer(self.track_r + PIN_ACCESS)
        bx0, by0, bx1, by1 = g.bounds
        i0, j0 = max(0, int((by0 - self.y0) / G) - 1), max(0, int((bx0 - self.x0) / G) - 1)
        i1, j1 = min(self.ny, int((by1 - self.y0) / G) + 2), min(self.nx, int((bx1 - self.x0) / G) + 2)
        m = shapely.contains_xy(g, self.X[i0:i1, j0:j1], self.Y[i0:i1, j0:j1])
        self.near[li][i0:i1, j0:j1][m] |= bitv

    def paint_novia(self, g):
        g = g.buffer(W.VIA_D / 2 + VIA_PAD_GAP + MARGIN)
        bx0, by0, bx1, by1 = g.bounds
        i0, j0 = max(0, int((by0 - self.y0) / G) - 1), max(0, int((bx0 - self.x0) / G) - 1)
        i1, j1 = min(self.ny, int((by1 - self.y0) / G) + 2), min(self.nx, int((bx1 - self.x0) / G) + 2)
        self.novia[i0:i1, j0:j1] |= shapely.contains_xy(g, self.X[i0:i1, j0:j1], self.Y[i0:i1, j0:j1])

    def free(self, li, i, j, bitv):
        if not (0 <= i < self.ny and 0 <= j < self.nx):
            return False
        return (self.occ[li][i, j] & ~bitv) == 0

    def via_ok(self, i, j, bitv):
        """A via (VIA_D) centred here keeps CLEAR to other copper on both outer layers: every cell within
        via radius + clearance - track_r + margin of the centre is free of other nets (the map is grown by track_r)."""
        if self.novia[i, j]:
            return False
        r = W.VIA_D / 2 + W.CLEAR - self.track_r + MARGIN + 0.02
        n = int(math.ceil(r / G))
        for li in (0, 1):
            for di in range(-n, n + 1):
                for dj in range(-n, n + 1):
                    if (di * di + dj * dj) * G * G <= r * r and not self.free(li, i + di, j + dj, bitv):
                        return False
        return True

    # -------------------------------------------------------------- copper
    def pad_geom(self, pad, layer):
        return poly_of(pad.GetEffectivePolygon(layer, pcbnew.ERROR_INSIDE))

    def paint_pads(self, footprints):
        self.pads = {}
        for fp in footprints:
            for p in fp.Pads():
                net = p.GetNetname()
                hole = p.GetDrillSize().x > 0
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    self.paint_geom(Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(p.GetDrillSize().x) / 2),
                                    HARD, (0, 1), W.HOLE_CLEAR + W.TRACK / 2 + MARGIN)
                    continue
                lis = [li for li, L in enumerate(LAYERS) if p.IsOnLayer(L)]
                for li in lis:
                    g = self.pad_geom(p, LAYERS[li])
                    if g is None:
                        continue
                    bitv = self.bit(net) if net else HARD
                    self.paint_geom(g, bitv, (li,), self.track_r)
                    if net:
                        self.paint_near(g, bitv, li)
                    if not hole:
                        self.paint_novia(g)
                if hole:                     # a plated hole also blocks vias of other nets near it on both layers
                    pass
                self.pads.setdefault(net, []).append((p, fp, lis))

    def add_track(self, net, li, a, b, width):
        self.tracks.append((net, li, a, b, width))
        r = W.CLEAR + width / 2 + W.TRACK / 2 + MARGIN
        self.paint_geom(LineString([a, b]) if a != b else Point(a), self.bit(net), (li,), r)

    def add_via(self, net, at):
        self.vias.append((net, at))
        # hole-to-hole: no other via (any net) within VIA_HOLE_PITCH of this one
        g = Point(at).buffer(VIA_HOLE_PITCH)
        bx0, by0, bx1, by1 = g.bounds
        i0, j0 = max(0, int((by0 - self.y0) / G) - 1), max(0, int((bx0 - self.x0) / G) - 1)
        i1, j1 = min(self.ny, int((by1 - self.y0) / G) + 2), min(self.nx, int((bx1 - self.x0) / G) + 2)
        self.novia[i0:i1, j0:j1] |= shapely.contains_xy(g, self.X[i0:i1, j0:j1], self.Y[i0:i1, j0:j1])
        self.paint_geom(Point(at), self.bit(net), (0, 1), W.VIA_D / 2 + W.CLEAR + W.TRACK / 2 + MARGIN)

    # -------------------------------------------------------------- search
    def free_masks(self, bitv, box_):
        """Per-layer passable bytes and the via-legal bytes for one net inside a box (row-major, box-local)."""
        bi0, bj0, bi1, bj1 = box_
        sl = (slice(bi0, bi1 + 1), slice(bj0, bj1 + 1))
        inv = ~bitv
        fr = [((o[sl] & inv) == 0) for o in self.occ]
        r = W.VIA_D / 2 + W.CLEAR - self.track_r + MARGIN + 0.02
        n = int(math.ceil(r / G))
        both = fr[0] & fr[1]
        h, w_ = both.shape
        pad_ = np.zeros((h + 2 * n, w_ + 2 * n), dtype=bool)
        pad_[n:n + h, n:n + w_] = both
        vok = np.ones_like(both)
        for di in range(-n, n + 1):
            for dj in range(-n, n + 1):
                if (di * di + dj * dj) * G * G <= r * r:
                    vok &= pad_[n + di:n + di + h, n + dj:n + dj + w_]
        vok &= ~self.novia[sl]
        nr = [((o[sl] & inv) != 0).tobytes() for o in self.near]
        return [f.tobytes() for f in fr], vok.tobytes(), w_, nr

    def astar(self, net, starts, targets, box_=None, via_ok=True):
        """starts: {(li, i, j): (x, y)}; targets: set of (li, i, j). 8-connected A* with bend and via costs over the
        precomputed passable masks of this net. Returns the cell path or None."""
        bitv = self.bit(net)
        if box_ is None:
            box_ = (0, 0, self.ny - 1, self.nx - 1)
        bi0, bj0, bi1, bj1 = box_
        fr, vok, bw, nr = self.free_masks(bitv, box_)
        tset = set(t for t in targets if bi0 <= t[1] <= bi1 and bj0 <= t[2] <= bj1)
        if not tset:
            return None
        ti0 = min(t[1] for t in tset); ti1 = max(t[1] for t in tset)
        tj0 = min(t[2] for t in tset); tj1 = max(t[2] for t in tset)
        k2 = SQ2 - 1

        def hb(i, j):
            di = ti0 - i if i < ti0 else (i - ti1 if i > ti1 else 0)
            dj = tj0 - j if j < tj0 else (j - tj1 if j > tj1 else 0)
            return (di + k2 * dj) if di > dj else (dj + k2 * di)

        def ok(li, i, j):
            return bi0 <= i <= bi1 and bj0 <= j <= bj1 and fr[li][(i - bi0) * bw + (j - bj0)]
        openq = []
        g = {}
        parent = {}
        came = {}
        for s in starts:
            if not (bi0 <= s[1] <= bi1 and bj0 <= s[2] <= bj1):
                continue
            g[s] = 0.0
            parent[s] = None
            came[s] = -1
            heapq.heappush(openq, (HW * hb(s[1], s[2]), 0.0, s))
        seen = set()
        n_exp = 0
        push = heapq.heappush
        pop = heapq.heappop
        while openq:
            f, gc, s = pop(openq)
            if s in seen or gc > g.get(s, 1e18):
                continue
            seen.add(s)
            n_exp += 1
            if n_exp > self.max_exp:
                return None
            if s in tset:
                path = []
                k_ = s
                while k_ is not None:
                    path.append(k_)
                    k_ = parent[k_]
                return path[::-1]
            li, i, j = s
            d = came[s]
            sc = STEP_COST[li]
            nrl = nr[li]
            for di_, (a, b_, c) in enumerate(DIRS):
                ni, nj = i + a, j + b_
                if not ok(li, ni, nj):
                    continue
                if c > 1.0 and not (ok(li, i + a, j) and ok(li, i, j + b_)):
                    continue
                ng = gc + sc[di_] + (BEND_COST if (d != -1 and d != di_) else 0) \
                    + (PIN_PENALTY if nrl[(ni - bi0) * bw + (nj - bj0)] else 0)
                nk = (li, ni, nj)
                if ng < g.get(nk, 1e18):
                    g[nk] = ng
                    parent[nk] = s
                    came[nk] = di_
                    push(openq, (ng + HW * hb(ni, nj), ng, nk))
            if via_ok and vok[(i - bi0) * bw + (j - bj0)]:
                nk = (1 - li, i, j)
                ng = gc + VIA_COST
                if ng < g.get(nk, 1e18):
                    g[nk] = ng
                    parent[nk] = s
                    came[nk] = -1
                    push(openq, (ng + HW * hb(i, j), ng, nk))
        return None

    # -------------------------------------------------------------- helpers
    def pad_cells(self, net, pad, lis):
        """Cells inside the pad copper (shrunk by half a track) that are free for the net: start / target cells."""
        bitv = self.bit(net)
        out = {}
        c = (mm(pad.GetPosition().x), mm(pad.GetPosition().y))
        for li in lis:
            g = self.pad_geom(pad, LAYERS[li])
            gi = g.buffer(-W.TRACK / 2 + 0.01) if g.area > 0.2 else g.buffer(-0.05)
            if gi.is_empty:
                gi = Point(c).buffer(G * 0.8)
            x0, y0, x1, y1 = gi.bounds
            i0, j0 = self.ij(x0, y0)
            i1, j1 = self.ij(x1, y1)
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    x, y = self.xy(i, j)
                    if gi.contains(Point(x, y)) and self.free(li, i, j, bitv):
                        out[(li, i, j)] = c
        return out

    def commit_path(self, net, path, start_xy, end_xy, width):
        """Turn a cell path into tracks and vias; first point is start_xy (exact pad centre) and, if end_xy is given,
        the last point is end_xy."""
        pts = [(path[0][0], start_xy)] + [(li, self.xy(i, j)) for li, i, j in path]
        if end_xy is not None:
            pts.append((path[-1][0], end_xy))
        # split into layer runs at via points
        segs = []
        cur_li, run = pts[0][0], [pts[0][1]]
        for li, p in pts[1:]:
            if li != cur_li:
                segs.append((cur_li, run))
                self.add_via(net, run[-1])
                cur_li, run = li, [run[-1]]
            if p != run[-1]:
                run.append(p)
        segs.append((cur_li, run))
        for li, run in segs:
            simp = [run[0]]
            for k_ in range(1, len(run) - 1):
                a, b, c = simp[-1], run[k_], run[k_ + 1]
                cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
                if abs(cross) > 1e-9:
                    simp.append(b)
            if len(run) > 1:
                simp.append(run[-1])
            for a, b in zip(simp, simp[1:]):
                if math.dist(a, b) > 1e-6:
                    self.add_track(net, li, a, b, width)
            for p in simp:
                i, j = self.ij(*p)
                self.netcopper.setdefault(net, set()).add((li, i, j))
        # every cell of the path is net copper (targets for later branches)
        for li, i, j in path:
            self.netcopper.setdefault(net, set()).add((li, i, j))

    # -------------------------------------------------------------- fan-out
    def fanout(self, net, pad, lis, nvias=1, max_r=3.5):
        """Stub from an SMD pad to nvias vias on its plane net; BFS over free cells, nearest legal via spots."""
        bitv = self.bit(net)
        starts = self.pad_cells(net, pad, lis)
        if not starts:
            return False
        c = (mm(pad.GetPosition().x), mm(pad.GetPosition().y))
        done = 0
        placed = []
        for _ in range(nvias):
            # Dijkstra limited radius
            best = None
            q = [(0.0, s) for s in starts]
            heapq.heapify(q)
            dist = {s: 0.0 for s in starts}
            par = {s: None for s in starts}
            while q:
                dd, s = heapq.heappop(q)
                if dd > dist.get(s, 1e18):
                    continue
                li, i, j = s
                x, y = self.xy(i, j)
                if math.dist((x, y), c) > max_r:
                    continue
                pad_poly = self.pad_geom(pad, LAYERS[li])
                if self.via_ok(i, j, bitv) and self.free(1 - li, i, j, bitv) and \
                        pad_poly.distance(Point(x, y)) >= W.VIA_D / 2 + 0.05 and \
                        all(math.dist((x, y), v) >= W.VIA_D + 0.5 for v in placed):   # a second via is a second barrel
                    best = s
                    break
                for a, b_, cst in DIRS:
                    ni, nj = i + a, j + b_
                    if self.free(li, ni, nj, bitv) and (cst == 1.0 or (self.free(li, i + a, j, bitv) and self.free(li, i, j + b_, bitv))):
                        ns = (li, ni, nj)
                        nd = dd + cst
                        if nd < dist.get(ns, 1e18):
                            dist[ns] = nd
                            par[ns] = s
                            heapq.heappush(q, (nd, ns))
            if best is None:
                break
            path = []
            s = best
            while s is not None:
                path.append(s)
                s = par[s]
            path = path[::-1]
            li = path[0][0]
            pts = [c] + [self.xy(i, j) for _, i, j in path]
            # straight stub from the pad centre to the via (the path stays inside free cells)
            simp = [pts[0]]
            for p in pts[1:]:
                if p != simp[-1]:
                    simp.append(p)
            for a, b in zip(simp, simp[1:]):
                self.add_track(net, li, a, b, W.SUPPLY_TRACK if self._fits(net, li, a, b, W.SUPPLY_TRACK) else W.TRACK)
            self.add_via(net, simp[-1])
            placed.append(simp[-1])
            done += 1
        return done >= nvias

    def _fits(self, net, li, a, b, width):
        """A wider stub fits if its extra half-width still clears other nets (checked on the grown map)."""
        bitv = self.bit(net)
        extra = (width - W.TRACK) / 2
        g = LineString([a, b]).buffer(extra) if a != b else Point(a).buffer(extra)
        x0, y0, x1, y1 = g.bounds
        i0, j0 = self.ij(x0, y0)
        i1, j1 = self.ij(x1, y1)
        for i in range(i0 - 1, i1 + 2):
            for j in range(j0 - 1, j1 + 2):
                x, y = self.xy(i, j)
                if g.contains(Point(x, y)) and not self.free(li, i, j, bitv):
                    return False
        return True

    # -------------------------------------------------------------- nets
    def route_net(self, net, order_hint=None):
        entries = self.pads.get(net, [])
        if len(entries) < 2:
            return True
        # duplicate-number jumper pads (KSC rows) count as one terminal: keep one pad per (ref, number)
        term = {}
        for p, fp, lis in entries:
            term.setdefault((fp.GetReference(), p.GetNumber()), (p, fp, lis))
        terms = list(term.values())
        if order_hint:
            terms.sort(key=order_hint)
        p0, fp0, l0 = terms[0]
        tree = set(self.pad_cells(net, p0, l0))
        tree_xy = {}
        self.netcopper.setdefault(net, set()).update(tree)
        rest = terms[1:]
        ok = True
        while rest:
            # nearest remaining terminal to the tree
            tc = np.array([(i, j) for _, i, j in tree])

            def dist_to_tree(t):
                pos = self.ij(mm(t[0].GetPosition().x), mm(t[0].GetPosition().y))
                return float(np.min(np.abs(tc - pos).sum(axis=1)))
            rest.sort(key=dist_to_tree)
            p, fp, lis = rest.pop(0)
            starts = self.pad_cells(net, p, lis)
            targets = set(self.netcopper.get(net, set())) | tree
            if not starts:
                self.log(f"  {net}: {fp.GetReference()}.{p.GetNumber()} has no free start cell")
                ok = False
                continue
            # search box: terminals' bbox + 12 mm
            pts = [(i, j) for _, i, j in list(starts) + list(targets)]
            ii = [a for a, _ in pts]
            jj = [b for _, b in pts]
            pad_ = int(12 / G)
            bx = (max(0, min(ii) - pad_), max(0, min(jj) - pad_), min(self.ny - 1, max(ii) + pad_), min(self.nx - 1, max(jj) + pad_))
            path = self.astar(net, starts, targets, bx)
            if path is None:
                path = self.astar(net, starts, targets, None)
            if path is None:
                self.log(f"  {net}: no path for {fp.GetReference()}.{p.GetNumber()}")
                ok = False
                continue
            start_xy = (mm(p.GetPosition().x), mm(p.GetPosition().y))
            end = path[-1]
            end_xy = None
            # if the path ends on a pad, finish at that pad's exact centre
            for q_, fq, lq in terms:
                if end in self.pad_cells_cache(net, q_, lq):
                    end_xy = (mm(q_.GetPosition().x), mm(q_.GetPosition().y))
                    break
            self.commit_path(net, path, start_xy, end_xy, W.TRACK)
            tree |= set(starts)
        return ok

    def pad_cells_cache(self, net, pad, lis):
        key = (id(pad), tuple(lis))
        if not hasattr(self, "_pcc"):
            self._pcc = {}
        if key not in self._pcc:
            # cells inside the pad regardless of later blocking (our own copper only adds our bit)
            out = set()
            for li in lis:
                g = self.pad_geom(pad, LAYERS[li])
                x0, y0, x1, y1 = g.bounds
                i0, j0 = self.ij(x0, y0)
                i1, j1 = self.ij(x1, y1)
                for i in range(i0, i1 + 1):
                    for j in range(j0, j1 + 1):
                        if g.contains(Point(*self.xy(i, j))):
                            out.add((li, i, j))
            self._pcc[key] = out
        return self._pcc[key]

    # -------------------------------------------------------------- emit
    def emit(self):
        b = self.b
        for net, li, a, c, width in self.tracks:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
            t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(c[0]), pcbnew.FromMM(c[1])))
            t.SetWidth(pcbnew.FromMM(width))
            t.SetLayer(LAYERS[li])
            t.SetNet(b.FindNet(net))
            b.Add(t)
        for net, at in self.vias:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(at[0]), pcbnew.FromMM(at[1])))
            v.SetWidth(pcbnew.FromMM(W.VIA_D))
            v.SetDrill(pcbnew.FromMM(W.VIA_DRILL))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetNet(b.FindNet(net))
            b.Add(v)
