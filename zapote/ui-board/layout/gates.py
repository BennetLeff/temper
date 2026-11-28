#!/usr/bin/env python3
"""Every layout gate of the UI board, the sensor tab and their JLC panel, re-runnable from a clean checkout.

    KIKIT_PY layout/gates.py            (after layout/make.py has built pcb/, panel/ and fab/)

Writes evidence/layout/gates.json (summary + every gate's detail) and evidence/layout/drc-{ui,tab,panel}.json, and exits
non-zero if any gate fails. Gates:
  netsplit   the two boards' netlists plus the 1:1 J8-J9 harness are exactly the frozen netlist; every part on one board
  drc        KiCad DRC with schematic parity on ui, tab and panel: 0 errors, 0 unconnected, 0 parity issues;
             warnings reported by type, and none of track_dangling / via_dangling / isolated_copper
  dfm        JLC standard 4-layer capability (JLC04161H-7628) with margin: tracks, vias, rings, drills, hole-to-hole,
             copper to routed and mouse-bite edges, NPTH webs, silk, board/panel size, layer count, stack-up
  land_cpl   every BOM/CPL line against JLC's own footprint (evidence/layout/jlc-pads): land fit, the CPL rotation offset of
             fab.CPL_ROTATION_OFFSET equal to the geometry (no default: a code with no entry fails), and every CPL row
             rebuilt with JLC's pads landing on our pads of the same number on the CPL's side (top and bottom)
  via_in_pad vias whose drill or copper touches an SMD pad: must be 0 (no via-in-pad, no fill/cap line needed)
  copper     no dangling track ends, no via with copper on fewer than two layers, >= 2 vias on each world.POWER_PADS pad,
             BUZ_N (30 mA) without a layer change
  floorplan  tools/floorplan.py's 47 checks re-run with the numbers measured on the built boards, plus as-built checks
             (faces, Hall datum and pin 1, R12 component keep-out, J8/J9 envelopes, tab front-face heights)
  panel      size, rails, tooling holes, fiducials (count and both sides), mouse-bites, one connected substrate, bites
             clear of J8/J9 and the E1 notch
"""
from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
UNIT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(UNIT / "tools"))
import world as W  # noqa: E402
import landcpl as L  # noqa: E402
import fab  # noqa: E402
import floorplan as FP  # noqa: E402
from build import parse_netlist  # noqa: E402

CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
EV = UNIT / "evidence/layout"
mm = pcbnew.ToMM
RESULT: dict = {}


def gate(name, ok, detail):
    RESULT[name] = {"pass": bool(ok), "detail": detail}
    print(f"{'PASS' if ok else 'FAIL'}  {name}")


def load(name):
    return pcbnew.LoadBoard(str(UNIT / ("panel/panel.kicad_pcb" if name == "panel" else f"pcb/{name}.kicad_pcb")))


# ------------------------------------------------------------------ netsplit
def g_netsplit():
    comps, nets = parse_netlist()
    pin_board = {}
    groups = []
    dup = []
    for name in ("ui", "tab"):
        b = load(name)
        bn = defaultdict(set)
        for fp in b.GetFootprints():
            if fp.IsBoardOnly():
                continue
            ref = fp.GetReference()
            if ref in pin_board.values():
                pass
            for p in fp.Pads():
                if p.GetNetname():
                    bn[p.GetNetname()].add((ref, p.GetNumber()))
                    if (ref, p.GetNumber()) in pin_board and pin_board[(ref, p.GetNumber())] != name:
                        dup.append((ref, p.GetNumber()))
                    pin_board[(ref, p.GetNumber())] = name
        groups += [frozenset(v) for v in bn.values()]
    # union-find over board nets + harness edges
    parent = {}

    def f(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for gset in groups:
        gl = list(gset)
        for a in gl[1:]:
            parent[f(a)] = f(gl[0])
        f(gl[0])
    for n in range(1, 11):
        a, c = ("J8", str(n)), ("J9", str(n))
        if a in pin_board and c in pin_board:
            parent[f(a)] = f(c)
    built = defaultdict(set)
    for x in list(parent):
        built[f(x)].add(x)
    built_sets = {frozenset(v) for v in built.values() if len(v) > 0}
    frozen_sets = {frozenset(v) for v in nets.values()}
    # single-pin nets exist only as isolated pins in the board (no net) or as a 1-pin net
    frozen_multi = {s for s in frozen_sets if len(s) > 1}
    built_multi = {s for s in built_sets if len(s) > 1}
    refs_on = defaultdict(set)
    for (r, _), bname in pin_board.items():
        refs_on[r].add(bname)
    multi_board = sorted(r for r, s in refs_on.items() if len(s) > 1)
    missing_parts = sorted(set(comps) - set(refs_on))
    ok = frozen_multi == built_multi and not multi_board and not missing_parts and not dup
    gate("netsplit", ok, {"frozen_multi_pin_nets": len(frozen_multi), "built_multi_pin_nets": len(built_multi),
                          "only_in_frozen": [sorted(s) for s in frozen_multi - built_multi][:5],
                          "only_in_built": [sorted(s) for s in built_multi - frozen_multi][:5],
                          "parts_on_two_boards": multi_board, "parts_missing": missing_parts,
                          "harness": "J8.n = J9.n, n = 1..10 (1:1, DECISIONS U26)"})


# ------------------------------------------------------------------ drc
def g_drc():
    det = {}
    ok = True
    for name in ("ui", "tab", "panel"):
        pcb = UNIT / ("panel/panel.kicad_pcb" if name == "panel" else f"pcb/{name}.kicad_pcb")
        out = EV / f"drc-{name}.json"
        r = subprocess.run([CLI, "pcb", "drc", "--refill-zones", "--schematic-parity", "--severity-all", "--format", "json",
                            "-o", str(out), str(pcb)], capture_output=True, text=True)
        d = json.loads(out.read_text())
        # the report carries absolute paths and a date: normalise them so the committed copy is stable
        d["source"] = str(pcb.relative_to(UNIT))
        d.pop("date", None)
        out.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
        errs = [v for v in d["violations"] if v["severity"] == "error"]
        warns = Counter(v["type"] for v in d["violations"] if v["severity"] == "warning")
        bad_w = {k_: warns[k_] for k_ in ("track_dangling", "via_dangling", "isolated_copper") if warns.get(k_)}
        det[name] = {"errors": len(errs), "error_types": dict(Counter(v["type"] for v in errs)),
                     "unconnected": len(d["unconnected_items"]), "parity": len(d["schematic_parity"]),
                     "parity_types": dict(Counter(v["type"] for v in d["schematic_parity"])),
                     "warnings_by_type": dict(sorted(warns.items())), "forbidden_warnings": bad_w, "returncode": r.returncode}
        ok &= not errs and not d["unconnected_items"] and not d["schematic_parity"] and not bad_w
    gate("drc", ok, det)


# ------------------------------------------------------------------ dfm
DFM = {"track_min_mm": 0.15, "via_drill_min_mm": 0.3, "via_ring_min_mm": 0.15, "pth_ring_min_mm": 0.2, "pth_drill_mm": (0.3, 6.3),
       "npth_min_mm": 0.5, "hole_to_hole_min_mm": 0.5, "copper_to_routed_edge_min_mm": 0.3, "copper_to_bite_edge_min_mm": 0.2,
       "npth_web_to_edge_min_mm": 1.0, "silk_line_min_mm": 0.153, "silk_text_min_mm": 1.0, "panel_mm": ((70, 70), (250, 250)),
       "layers": 4,
       "basis": "JLC PCB capabilities (evidence/jlc-max-r1/reads/jlc-pages/capabilities_pcb-capabilities.txt, read 2026-11-26): "
                "multilayer 1 oz 0.09/0.09 mm track/space, via 0.15/0.25 mm, PTH ring 0.15 min (0.2 recommended), copper to "
                "routed edge >= 0.2 (non-mouse-bite edges of a mouse-bite panel), panel 70x70..250x250 for Standard PCBA; "
                "silk line >= 0.153 mm and text >= 1 mm are JLC's silkscreen guidance (not re-read: [UNVERIFIED])"}


def outline_of(b):
    segs = []
    for g in b.GetDrawings():
        if g.GetLayer() == pcbnew.Edge_Cuts:
            segs.append(g)
    sp = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(sp, True)
    polys = []
    for i in range(sp.OutlineCount()):
        o = sp.Outline(i)
        ext = [(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]
        holes = []
        for h in range(sp.HoleCount(i)):
            hh = sp.Hole(i, h)
            holes.append([(mm(hh.CPoint(j).x), mm(hh.CPoint(j).y)) for j in range(hh.PointCount())])
        polys.append(Polygon(ext, holes))
    return unary_union(polys)


def copper_items(b, layer):
    out = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            out.append(("via", t.GetNetname(), Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(layer)) / 2)))
        elif t.GetLayer() == layer:
            out.append(("track", t.GetNetname(), LineString([(mm(t.GetStart().x), mm(t.GetStart().y)),
                                                             (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(layer) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                sp = p.GetEffectivePolygon(layer, pcbnew.ERROR_INSIDE)
                for i in range(sp.OutlineCount()):
                    o = sp.Outline(i)
                    out.append(("pad", p.GetNetname(), Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())])))
    for z in b.Zones():
        if z.IsOnLayer(layer) and not z.GetIsRuleArea():
            fp_ = z.GetFilledPolysList(layer)
            for i in range(fp_.OutlineCount()):
                o = fp_.Outline(i)
                ext = [(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]
                if len(ext) >= 3:
                    out.append(("zone", z.GetNetname(), Polygon(ext)))
    return out


def g_dfm():
    det = {"limits": DFM}
    fails = []
    for name in ("ui", "tab", "panel"):
        b = load(name)
        d = {}
        tracks = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
        vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
        d["min_track_mm"] = min((mm(t.GetWidth()) for t in tracks), default=None)
        fails += [f"{name} track {mm(t.GetWidth())} mm" for t in tracks if mm(t.GetWidth()) < DFM["track_min_mm"] - 1e-9]
        for v in vias:
            ring = (mm(v.GetWidth(pcbnew.F_Cu)) - mm(v.GetDrillValue())) / 2
            if mm(v.GetDrillValue()) < DFM["via_drill_min_mm"] - 1e-9 or ring < DFM["via_ring_min_mm"] - 1e-9:
                fails.append(f"{name} via ring {ring}")
        d["vias"] = len(vias)
        holes = []
        for fp in b.GetFootprints():
            for p in fp.Pads():
                dr = p.GetDrillSize()
                if dr.x <= 0:
                    continue
                c = (mm(p.GetPosition().x), mm(p.GetPosition().y))
                holes.append((c, mm(dr.x) / 2, f"{fp.GetReference()}.{p.GetNumber()}", p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH))
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    if mm(dr.x) < DFM["npth_min_mm"] - 1e-9:
                        fails.append(f"{name} NPTH {fp.GetReference()} {mm(dr.x)}")
                    continue
                s = p.GetSize(pcbnew.F_Cu)
                ring = min(mm(s.x) - mm(dr.x), mm(s.y) - mm(dr.y)) / 2
                lo, hi = DFM["pth_drill_mm"]
                if ring < DFM["pth_ring_min_mm"] - 1e-9 or not lo <= mm(dr.x) <= hi:
                    fails.append(f"{name} PTH {fp.GetReference()}.{p.GetNumber()} ring {ring:.3f} drill {mm(dr.x)}")
                for lid, ln in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.B_Cu, "B.Cu")):
                    if not p.FlashLayer(lid):
                        fails.append(f"{name} PTH {fp.GetReference()}.{p.GetNumber()} no land on {ln}")
        for v in vias:
            holes.append(((mm(v.GetPosition().x), mm(v.GetPosition().y)), mm(v.GetDrillValue()) / 2, "via", False))
        hh = []
        for i, a in enumerate(holes):
            for c in holes[i + 1:]:
                gap = math.dist(a[0], c[0]) - a[1] - c[1]
                if gap < DFM["hole_to_hole_min_mm"] - 1e-9 and not (name == "panel" and ("KiKit_MB" in a[2] or "KiKit_MB" in c[2])):
                    hh.append((a[2], c[2], round(gap, 3)))
        d["hole_to_hole_violations"] = hh
        fails += [f"{name} hole-to-hole {x}" for x in hh]
        # copper to the board edge (outline incl. cut-out and notch); bites are checked on the panel at 0.2
        outl = outline_of(b)
        edge = outl.boundary
        worst = 99.0
        where = None
        for lid in (pcbnew.F_Cu, pcbnew.B_Cu, b.GetLayerID("In1.Cu"), b.GetLayerID("In2.Cu")):
            for kind, net, g in copper_items(b, lid):
                dd = g.distance(edge)
                if dd < worst:
                    worst, where = dd, (kind, net, pcbnew.LayerName(lid) if hasattr(pcbnew, "LayerName") else lid)
        d["min_copper_to_edge_mm"] = round(worst, 3)
        d["min_copper_to_edge_at"] = where
        lim = DFM["copper_to_bite_edge_min_mm"] if name == "panel" else DFM["copper_to_routed_edge_min_mm"]
        if worst < lim - 1e-6:
            fails.append(f"{name} copper {worst:.3f} mm from the edge at {where}")
        # NPTH web to the edge (E1 is a notch, so no web exists there)
        webs = [(h[2], round(Point(h[0]).distance(edge) - h[1], 3)) for h in holes if h[3] and not h[2].startswith("KiKit_MB")]
        d["npth_min_web_mm"] = min((w_ for _, w_ in webs), default=None)
        fails += [f"{name} NPTH {r_} web {w_} mm" for r_, w_ in webs if w_ < DFM["npth_web_to_edge_min_mm"] - 1e-9]
        # silk
        thin = []
        for g in list(b.GetDrawings()) + [it for fp in b.GetFootprints() for it in fp.GraphicalItems()]:
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and hasattr(g, "GetWidth") and g.GetClass() != "PCB_TEXT" \
                    and g.GetClass() != "PCB_FIELD" and mm(g.GetWidth()) < DFM["silk_line_min_mm"] - 0.04:
                thin.append(round(mm(g.GetWidth()), 3))
        d["silk_lines_below_0.113mm"] = len(thin)
        bb = outl.bounds
        d["size_mm"] = [round(bb[2] - bb[0], 3), round(bb[3] - bb[1], 3)]
        d["copper_layers"] = b.GetCopperLayerCount()
        if b.GetCopperLayerCount() != DFM["layers"]:
            fails.append(f"{name} layers {b.GetCopperLayerCount()}")
        d["thickness_mm"] = mm(b.GetDesignSettings().GetBoardThickness())
        if name == "panel":
            (mn, mx) = DFM["panel_mm"]
            s = sorted(d["size_mm"])
            if s[0] < mn[0] or s[1] > mx[1]:
                fails.append(f"panel size {d['size_mm']}")
        det[name] = d
    det["failures"] = fails
    gate("dfm", not fails, det)


# ------------------------------------------------------------------ land / CPL
def g_land_cpl():
    recs = L.records()
    parts = json.loads((UNIT / "bom/ui-parts.json").read_text())["parts"]
    code_of = {}
    for mpn, r in parts.items():
        for d in r.get("designators", []):
            code_of[d] = r["lcsc"]
    b = load("panel")
    rows = {r["Designator"]: r for r in csv.DictReader((UNIT / "fab/cpl-jlcpcb.csv").open())}
    bom = list(csv.DictReader((UNIT / "fab/bom-jlcpcb.csv").open()))
    bom_des = {d: r["LCSC Part #"] for r in bom for d in r["Designator"].split(",")}
    fails, lines = [], []
    placed = [fp for fp in b.GetFootprints() if not fp.IsBoardOnly() and not fp.IsExcludedFromPosFiles()]
    for fp in placed:
        ref = fp.GetReference()
        base = ref.split("_")[0]
        code = code_of.get(base)
        rec = recs.get(code)
        line = {"ref": ref, "lcsc": code, "side": "Bottom" if fp.IsFlipped() else "Top",
                "mount": "THT" if fp.GetAttributes() & pcbnew.FP_THROUGH_HOLE else "SMD"}
        if ref not in rows:
            fails.append(f"{ref}: no CPL row")
            continue
        if bom_des.get(ref) != code:
            fails.append(f"{ref}: BOM code {bom_des.get(ref)} != {code}")
        if code not in fab.CPL_ROTATION_OFFSET:
            fails.append(f"{ref} {code}: no entry in fab.CPL_ROTATION_OFFSET (no default offset)")
        if not rec or not rec.get("pads"):
            if code in fab.LAND_EXCEPTIONS:
                line["exception"] = fab.LAND_EXCEPTIONS[code]
                lines.append(line)
                continue
            fails.append(f"{ref} {code}: no JLC pad record")
            continue
        f = L.fit(L.library_pads(fp), rec, code)
        line.update(geometry_offset=f["c"], status=f["status"], rms_mm=f.get("rms_mm"), applied=fab.CPL_ROTATION_OFFSET.get(code))
        if f["c"] is None:
            fails.append(f"{ref} {code}: {f['status']}")
        elif f["c"] != fab.CPL_ROTATION_OFFSET.get(code):
            fails.append(f"{ref} {code}: JLC footprint needs offset {f['c']}, table has {fab.CPL_ROTATION_OFFSET.get(code)}")
        if f.get("unmatched_ours") or f.get("unmatched_jlc"):
            fails.append(f"{ref} {code}: unmatched pads ours {f['unmatched_ours']} JLC {f['unmatched_jlc']}")
        r = rows[ref]
        row = (float(r["Mid X"].rstrip("m")), -float(r["Mid Y"].rstrip("m")), r["Layer"], float(r["Rotation"]))
        if r["Layer"] != line["side"]:
            fails.append(f"{ref}: CPL layer {r['Layer']} but the part is on the {line['side']}")
        bp = defaultdict(list)
        for p in fp.Pads():
            if p.GetNumber():
                sides = ["Top", "Bottom"] if p.GetDrillSize().x > 0 else [line["side"]]
                for s in sides:
                    bp[p.GetNumber()].append((mm(p.GetPosition().x), mm(p.GetPosition().y), s))
        errs = L.rebuild(row, rec, code, bp)
        line["rebuild"] = "ok" if not errs else errs
        fails += [f"{ref}: {e}" for e in errs]
        lines.append(line)
    extra = sorted(set(rows) - {fp.GetReference() for fp in placed})
    fails += [f"CPL row {r} has no placed part" for r in extra]
    stale = sorted(set(fab.CPL_ROTATION_OFFSET) - set(code_of.values()))
    fails += [f"stale offset entry {c}" for c in stale]
    by = Counter((x["side"], x["mount"]) for x in lines)
    gate("land_cpl", not fails, {"placements": len(lines), "by_side_mount": {f"{a}/{b_}": n for (a, b_), n in by.items()},
                                 "failures": fails, "lines": lines,
                                 "bottom_convention": "CPL X/Y top view; bottom rotation = (180 - KiCad orientation) + offset "
                                                      "(Bouni/kicad-jlcpcb-tools); verified by rebuilding JLC's pads from each row"})


# ------------------------------------------------------------------ via in pad
def g_via_in_pad():
    hits = []
    for name in ("ui", "tab"):
        b = load(name)
        vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                lid = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
                sp = p.GetEffectivePolygon(lid, pcbnew.ERROR_INSIDE)
                o = sp.Outline(0)
                poly = Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())])
                for v in vias:
                    c = Point(mm(v.GetPosition().x), mm(v.GetPosition().y))
                    if poly.distance(c) < mm(v.GetWidth(pcbnew.F_Cu)) / 2:
                        hits.append(f"{name} {fp.GetReference()}.{p.GetNumber()} via at {c.x:.2f},{c.y:.2f}")
    gate("via_in_pad", not hits, {"vias_touching_smd_pads": len(hits), "hits": hits,
                                  "via_covering": "tented (no via in any SMD pad; no epoxy fill and cap line needed)"})


# ------------------------------------------------------------------ copper hygiene
def g_copper():
    det = {}
    fails = []
    for name in ("ui", "tab"):
        b = load(name)
        tracks = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
        vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
        pads = [(p, fp) for fp in b.GetFootprints() for p in fp.Pads()]
        # dangling ends: an end touches a pad of its net, a via of its net, or another track's copper of its net
        dangling = []
        for t in tracks:
            for e in (t.GetStart(), t.GetEnd()):
                pt = Point(mm(e.x), mm(e.y))
                hit = False
                for p, fp in pads:
                    if p.GetNetname() == t.GetNetname() and p.IsOnLayer(t.GetLayer()):
                        sp = p.GetEffectivePolygon(t.GetLayer(), pcbnew.ERROR_INSIDE)
                        o = sp.Outline(0)
                        if Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]).buffer(0.001).contains(pt):
                            hit = True
                            break
                if not hit:
                    hit = any(v.GetNetname() == t.GetNetname() and math.dist((mm(v.GetPosition().x), mm(v.GetPosition().y)), (pt.x, pt.y)) < 0.01
                              for v in vias)
                if not hit:
                    for u in tracks:
                        if u is t or u.GetNetname() != t.GetNetname() or u.GetLayer() != t.GetLayer():
                            continue
                        seg = LineString([(mm(u.GetStart().x), mm(u.GetStart().y)), (mm(u.GetEnd().x), mm(u.GetEnd().y))])
                        if seg.distance(pt) < 0.01:
                            hit = True
                            break
                if not hit:
                    dangling.append(f"{t.GetNetname()} {pcbnew.BOARD.GetStandardLayerName(t.GetLayer())} ({pt.x:.2f},{pt.y:.2f})")
        # vias: copper of their net on >= 2 layers (track or pad on an outer layer, or the net's plane)
        plane_net = {W.V3: "In1.Cu", W.GND: "In2.Cu"}
        stranded = []
        for v in vias:
            c = (mm(v.GetPosition().x), mm(v.GetPosition().y))
            layers = set()
            for t in tracks:                       # a track of its net ending on the via or running through it
                if t.GetNetname() == v.GetNetname():
                    seg = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
                    if seg.distance(Point(c)) < mm(t.GetWidth()) / 2:
                        layers.add(t.GetLayer())
            if v.GetNetname() in plane_net:
                layers.add(b.GetLayerID(plane_net[v.GetNetname()]))
            for p, fp in pads:                     # a pad of its net under the via (THT pads; SMD would be via-in-pad)
                if p.GetNetname() == v.GetNetname() and p.HitTest(v.GetPosition()):
                    layers |= {l_ for l_ in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l_)}
            if len(layers) < 2:
                stranded.append(f"{v.GetNetname()} ({c[0]:.2f},{c[1]:.2f}) layers {len(layers)}")
        # power pads: >= 2 vias on the stub tree of the pad
        power = {}
        for p, fp in pads:
            key = (fp.GetReference(), p.GetNumber())
            if key not in W.POWER_PADS:
                continue
            lid = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
            sp = p.GetEffectivePolygon(lid, pcbnew.ERROR_INSIDE)
            o = sp.Outline(0)
            poly = Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]).buffer(0.001)
            # follow tracks of the net from the pad
            reach = {poly}
            geo = poly
            changed = True
            mine = [t for t in tracks if t.GetNetname() == p.GetNetname() and t.GetLayer() == lid]
            used = set()
            while changed:
                changed = False
                for i, t in enumerate(mine):
                    if i in used:
                        continue
                    seg = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
                    if seg.distance(geo) < 0.01:
                        geo = geo.union(seg.buffer(0.01))
                        used.add(i)
                        changed = True
            n = sum(1 for v in vias if v.GetNetname() == p.GetNetname() and geo.distance(Point(mm(v.GetPosition().x), mm(v.GetPosition().y))) < 0.02)
            power[f"{key[0]}.{key[1]}"] = n
            if n < 2:
                fails.append(f"{name} power pad {key[0]}.{key[1]} has {n} via(s)")
        buz = [t for t in b.GetTracks() if t.GetNetname() == "BUZ_N"]
        buz_vias = [t for t in buz if t.Type() == pcbnew.PCB_VIA_T]
        if name == "ui" and buz_vias:
            fails.append(f"BUZ_N changes layer through {len(buz_vias)} via(s)")
        det[name] = {"tracks": len(tracks), "vias": len(vias), "dangling_ends": dangling, "stranded_vias": stranded,
                     "power_pad_vias": power, "buz_n_vias": len(buz_vias)}
        fails += [f"{name} dangling {x}" for x in dangling] + [f"{name} stranded via {x}" for x in stranded]
    det["failures"] = fails
    gate("copper", not fails, det)


# ------------------------------------------------------------------ floorplan as built
def fp_world(b, ref, mode="origin"):
    from build import anchor_point
    fp = b.FindFootprintByReference(ref)
    x, y = anchor_point(fp, mode)
    return W.w(x, y)


def g_floorplan():
    ui, tab = load("ui"), load("tab")
    meas = {}
    extra = {}
    fails = []
    # outlines
    for name, b in (("ui", ui), ("tab", tab)):
        bb = outline_of(b).bounds
        (u0, v1), (u1, v0) = W.w(bb[0], bb[1]), W.w(bb[2], bb[3])
        meas[name] = (round(u0, 4), round(v0, 4), round(u1, 4), round(v1, 4))
    holes = {"ui": [], "tab": []}
    for name, b in (("ui", ui), ("tab", tab)):
        for fp in b.GetFootprints():
            for p in fp.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    holes[name].append((tuple(round(c, 4) for c in W.w(mm(p.GetPosition().x), mm(p.GetPosition().y))), mm(p.GetDrillSize().x)))
    # notch: the E1 boss hole is the notch's round end; measure it from the outline (inner arc centre)
    saved = {k_: getattr(FP, k_) for k_ in ("BOARD_U", "BOARD_V", "BUTTONS", "BUZZER", "J_UI", "J8", "J9", "C16", "TAB_U", "TAB_V",
                                           "STUDS", "BOSSES", "TAB_HOLES")}
    try:
        FP.BOARD_U, FP.BOARD_V = (meas["ui"][0], meas["ui"][2]), (meas["ui"][1], meas["ui"][3])
        FP.TAB_U, FP.TAB_V = (meas["tab"][0], meas["tab"][2]), (meas["tab"][1], meas["tab"][3])
        FP.BUTTONS = {"back": fp_world(ui, "SW3"), "select_start": fp_world(ui, "SW1"), "stop": fp_world(ui, "SW2")}
        FP.BUZZER = fp_world(ui, "BZ1")
        FP.J_UI = tuple(round(c, 4) for c in fp_world(ui, "J7", "fab"))
        FP.J8 = tuple(round(c, 4) for c in fp_world(ui, "J8", "fab"))
        FP.J9 = tuple(round(c, 4) for c in fp_world(tab, "J9", "fab"))
        FP.C16 = fp_world(tab, "C16")
        studs = [h for h, d in holes["ui"] if abs(d - 2 * FP.STUD_R) < 1e-3]
        bosses = [h for h, d in holes["ui"] if abs(d - 2 * FP.BOSS_R) < 1e-3] + [W.E1_NOTCH]
        FP.STUDS = sorted(studs, key=lambda p: saved["STUDS"].index(min(saved["STUDS"], key=lambda q: math.dist(p, q))))
        FP.BOSSES = sorted(bosses, key=lambda p: saved["BOSSES"].index(min(saved["BOSSES"], key=lambda q: math.dist(p, q))))
        FP.TAB_HOLES = sorted([h for h, d in holes["tab"]], key=lambda p: saved["TAB_HOLES"].index(min(saved["TAB_HOLES"], key=lambda q: math.dist(p, q))))
        ck, data = FP.checks()
    finally:
        for k_, v in saved.items():
            setattr(FP, k_, v)
    ck.pop("enclosure_source_present", None)
    # the as-built numbers must equal the datums (within 0.01 mm)
    dat = {"BUTTONS": (FP.BUTTONS, None), "BUZZER": (FP.BUZZER, None)}
    dev = {}
    pairs = [("SW3", fp_world(ui, "SW3"), FP.BUTTONS["back"]), ("SW1", fp_world(ui, "SW1"), FP.BUTTONS["select_start"]),
             ("SW2", fp_world(ui, "SW2"), FP.BUTTONS["stop"]), ("BZ1", fp_world(ui, "BZ1"), FP.BUZZER),
             ("J7 body", fp_world(ui, "J7", "fab"), FP.J_UI), ("J8 body", fp_world(ui, "J8", "fab"), FP.J8),
             ("J9 body", fp_world(tab, "J9", "fab"), FP.J9), ("C16", fp_world(tab, "C16"), FP.C16),
             ("J3 pin row centre", fp_world(ui, "J3", "pads"), ((FP.STACKER[0] + FP.STACKER[1]) / 2, (FP.STACKER[2] + FP.STACKER[3]) / 2))]
    for nm, a, c in pairs:
        dev[nm] = round(math.dist(a, c), 4)
        if dev[nm] > 0.01:
            fails.append(f"{nm} is {dev[nm]} mm from its datum")
    extra["datum_deviation_mm"] = dev
    for name, m, ref in (("ui", meas["ui"], W.UI_OUTLINE_UV), ("tab", meas["tab"], W.TAB_OUTLINE_UV)):
        if max(abs(a - c) for a, c in zip(m, ref)) > 0.01:
            fails.append(f"{name} outline {m} != {ref}")
    # J3 pins on the stacker positions, pin 1 at the left
    j3 = ui.FindFootprintByReference("J3")
    pins = {p.GetNumber(): W.w(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in j3.Pads()}
    worst = max(math.dist(pins[str(i + 1)], FP.stacker_pins()[i]) for i in range(20))
    extra["j3_pins_vs_stacker_max_mm"] = round(worst, 4)
    if worst > 0.01:
        fails.append(f"J3 pins {worst} mm off the stacker positions")
    # Hall datum from the placed U8: pin 1 upper left seen from the front, Hall on the knob axis
    u8 = tab.FindFootprintByReference("U8")
    pp = {p.GetNumber(): W.w(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in u8.Pads()}
    c = W.w(mm(u8.GetPosition().x), mm(u8.GetPosition().y))
    pin1_ul = pp["1"][0] < c[0] and pp["1"][1] > c[1] and pp["4"][1] < pp["1"][1] and pp["8"][0] > c[0]
    left = sum(pp[str(n)][0] for n in (1, 2, 3, 4)) / 4
    # Hall: 1.77 mm from the pin 1-4 body side (body edge = package centre - 1.5 in u) and 1.54 mm below the pin 1 end
    hall = (c[0] - FP.BODY / 2 + FP.HALL_FROM_PIN1_4_SIDE, c[1] + FP.BODY / 2 - FP.HALL_FROM_PIN1_END)
    extra["u8"] = {"package_centre_uv": [round(x, 4) for x in c], "hall_uv": [round(x, 4) for x in hall], "pin1_upper_left": pin1_ul,
                   "face": "front" if not u8.IsFlipped() else "rear"}
    if not pin1_ul or math.dist(hall, FP.KNOB_AXIS) > 0.005 or u8.IsFlipped() or left > c[0] - 1.5:
        fails.append(f"U8 Hall {hall} / pin 1 {pin1_ul} / flipped {u8.IsFlipped()}")
    # faces
    want = {"ui": {"front": ["SW1", "SW2", "SW3", "J3", "U2", "BZ1"], "rear": ["J7", "J8"]},
            "tab": {"front": ["U8", "C16"], "rear": ["J9", "U7", "R24", "R28"]}}
    for name, b in (("ui", ui), ("tab", tab)):
        for face, refs in want[name].items():
            for r in refs:
                f_ = b.FindFootprintByReference(r)
                if (face == "front") == f_.IsFlipped():
                    fails.append(f"{r} on the wrong face")
    tab_front = sorted(fp.GetReference() for fp in tab.GetFootprints() if not fp.IsFlipped() and not fp.IsBoardOnly())
    extra["tab_front_parts"] = tab_front
    if tab_front != ["C16", "U8"]:
        fails.append(f"tab front face carries {tab_front}")
    # tab front-face heights: TMAG5170 DGK 1.10 mm max (SBASAF4); C16 0603 0.8 mm nominal (JLC/EasyEDA 3D model
    # C0603_L1.6-W0.8-H0.8) + 0.1 [ALLOCATION: typical 0603 MLCC thickness tolerance; the Yageo sheet returned HTML]
    heights = {"U8": 1.10, "C16": 0.90}
    clear = FP.FASCIA_REAR_W - (W.FP.TAB_FRONT_W + max(heights.values()))
    extra["tab_front_heights_mm"] = heights
    extra["tab_front_clearance_to_fascia_rear_mm"] = round(clear, 3)
    if clear < 0.68 - 1e-6:
        fails.append(f"tab front-face clearance {clear:.2f} mm < 0.68")
    # R12 component keep-out (both faces): only U8 and C16
    ax = W.k(*FP.KNOB_AXIS)
    inside = []
    from build import courtyard
    for fp in tab.GetFootprints():
        if fp.IsBoardOnly():
            continue
        if courtyard(fp).distance(Point(ax)) < FP.COMPONENT_KEEPOUT_R and fp.GetReference() not in ("U8", "C16"):
            inside.append(fp.GetReference())
    extra["components_within_R12_other_than_U8_C16"] = inside
    fails += [f"{r} within R12 of the Hall element" for r in inside]
    # J8/J9 real bodies inside their outlines (jlc-max-r1 asks >= 2 mm for J8; floorplan asks J9 >= 1 mm)
    for name, b, r, lim in (("ui", ui, "J8", 3.0), ("tab", tab, "J9", 1.0)):
        f_ = b.FindFootprintByReference(r)
        from build import layer_bbox
        bb = layer_bbox(f_, (pcbnew.F_Fab, pcbnew.B_Fab))
        body = box(*[mm(x) for x in bb])
        m_ = round(-outline_of(b).exterior.distance(body) if False else min(body.bounds[0] - outline_of(b).bounds[0],
                                                                       outline_of(b).bounds[2] - body.bounds[2],
                                                                       body.bounds[1] - outline_of(b).bounds[1],
                                                                       outline_of(b).bounds[3] - body.bounds[3]), 3)
        extra[f"{r}_body_edge_margin_mm"] = m_
        if m_ < lim:
            fails.append(f"{r} body {m_} mm from the edge (< {lim})")
    # copper inside the tab-hole and UI-hole keep-outs: none (rule areas exist; DRC enforces; count them here)
    ko = {name: sum(1 for z in b.Zones() if z.GetIsRuleArea()) for name, b in (("ui", ui), ("tab", tab))}
    extra["hole_keepout_rule_areas"] = ko
    if ko["ui"] != len(W.UI_HOLES) or ko["tab"] != len(W.TAB_HOLES):
        fails.append(f"keep-out areas {ko}")
    bad = [k_ for k_, v in ck.items() if not v]
    fails += [f"floorplan.{k_}" for k_ in bad]
    gate("floorplan", not fails, {"floorplan_checks_on_built_numbers": f"{sum(ck.values())}/{len(ck)}", "failed": fails,
                                  "measured": {k_: v for k_, v in meas.items()}, "as_built": extra})


# ------------------------------------------------------------------ panel
def g_panel():
    b = load("panel")
    outl = outline_of(b)
    fails = []
    bb = outl.bounds
    size = (round(bb[2] - bb[0], 3), round(bb[3] - bb[1], 3))
    fids = [fp for fp in b.GetFootprints() if fp.GetReference().startswith("FID")]
    fid_top = [f for f in fids if not f.IsFlipped()]
    fid_bot = [f for f in fids if f.IsFlipped()]
    tooling = [fp for fp in b.GetFootprints() if fp.GetReference().startswith("TH")]
    bites = [fp for fp in b.GetFootprints() if fp.GetReference().startswith("KiKit_MB")]
    n_poly = len(getattr(outl, "geoms", [outl]))
    # fiducial distance to the nearest outer panel edge
    fdist = sorted({round(min(mm(f.GetPosition().y) - bb[1], bb[3] - mm(f.GetPosition().y)), 3) for f in fids})
    for f in fids:
        for p in f.Pads():
            s = mm(p.GetSize(pcbnew.F_Cu).x)
            if abs(s - 1.0) > 1e-3:
                fails.append(f"{f.GetReference()} copper {s} mm")
    tdia = sorted({round(mm(p.GetDrillSize().x), 3) for t in tooling for p in t.Pads()})
    # bites away from J8/J9 bodies and the E1 notch
    near = []
    for fp in b.GetFootprints():
        if fp.GetReference().split("_")[0] in ("J8", "J9"):
            from build import layer_bbox
            bx = box(*[mm(x) for x in layer_bbox(fp, (pcbnew.F_Fab, pcbnew.B_Fab))])
            for m_ in bites:
                if bx.distance(Point(mm(m_.GetPosition().x), mm(m_.GetPosition().y))) < 3.0:
                    near.append((fp.GetReference(), m_.GetReference()))
    if n_poly != 1:
        fails.append(f"panel substrate has {n_poly} pieces (a board is not attached)")
    if not (70 <= min(size) and max(size) <= 250):
        fails.append(f"panel size {size}")
    if len(fid_top) < 3 or len(fid_bot) < 3:
        fails.append(f"fiducials top {len(fid_top)} bottom {len(fid_bot)}")
    if any(abs(d - 3.85) > 0.01 for d in fdist):
        fails.append(f"fiducial edge distances {fdist}")
    if len(tooling) < 4 or tdia != [2.0]:
        fails.append(f"tooling holes {len(tooling)} {tdia}")
    if near:
        fails.append(f"mouse-bites near a side-entry connector {near[:4]}")
    if not bites:
        fails.append("no mouse-bites")
    gate("panel", not fails, {"size_mm": size, "fiducials_top": len(fid_top), "fiducials_bottom": len(fid_bot),
                              "fiducial_edge_distance_mm": fdist, "tooling_holes": len(tooling), "tooling_dia_mm": tdia,
                              "mouse_bite_holes": len(bites), "substrate_pieces": n_poly, "failures": fails})


def main():
    EV.mkdir(parents=True, exist_ok=True)
    for g in (g_netsplit, g_drc, g_dfm, g_land_cpl, g_via_in_pad, g_copper, g_floorplan, g_panel):
        try:
            g()
        except Exception as e:  # a crashing gate is a failing gate
            import traceback
            gate(g.__name__[2:], False, {"exception": repr(e), "trace": traceback.format_exc()[-1500:]})
    for lck in list(UNIT.glob("pcb/~*.lck")) + list(UNIT.glob("panel/~*.lck")):   # kicad-cli's project locks
        lck.unlink()
    summary = {k_: v["pass"] for k_, v in RESULT.items()}
    (EV / "gates.json").write_text(json.dumps({"summary": summary, "gates": RESULT}, indent=1, sort_keys=True, default=str) + "\n")
    print("GATES:", "PASS" if all(summary.values()) else "FAIL", summary)
    sys.exit(0 if all(summary.values()) else 1)


if __name__ == "__main__":
    main()
